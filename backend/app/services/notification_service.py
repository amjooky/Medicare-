"""
Notification Service - Multi-channel notification delivery
Supports: Push (FCM), SMS (Twilio), Email (SMTP)
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
import logging

from app.models import (
    NotificationLog, NotificationChannel, NotificationStatus,
    DeviceToken, User, Alert
)

logger = logging.getLogger(__name__)


class NotificationService:
    """Unified notification service for all channels"""
    
    def __init__(self, db: Session):
        self.db = db
    
    async def send_notification(
        self,
        user_id: str,
        title: str,
        body: str,
        channel: NotificationChannel = NotificationChannel.PUSH,
        alert_id: Optional[str] = None,
        alarm_instance_id: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None
    ) -> NotificationLog:
        """Send notification via specified channel"""
        
        # Create notification log
        log = NotificationLog(
            user_id=user_id,
            channel=channel,
            title=title,
            body=body,
            alert_id=alert_id,
            alarm_instance_id=alarm_instance_id,
            extra_data=data or {}
        )
        
        try:
            if channel == NotificationChannel.PUSH:
                success = await self._send_push(user_id, title, body, data)
            elif channel == NotificationChannel.SMS:
                success = await self._send_sms(user_id, body)
            elif channel == NotificationChannel.EMAIL:
                success = await self._send_email(user_id, title, body)
            else:
                success = False
            
            if success:
                log.status = NotificationStatus.SENT
                log.sent_at = datetime.utcnow()
            else:
                log.status = NotificationStatus.FAILED
                log.failed_at = datetime.utcnow()
                log.failure_reason = "Delivery failed"
                
        except Exception as e:
            logger.error(f"Notification failed: {str(e)}")
            log.status = NotificationStatus.FAILED
            log.failed_at = datetime.utcnow()
            log.failure_reason = str(e)
        
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        
        return log
    
    async def send_to_multiple(
        self,
        user_ids: List[str],
        title: str,
        body: str,
        channels: List[NotificationChannel] = None,
        **kwargs
    ) -> List[NotificationLog]:
        """Send notification to multiple users"""
        if channels is None:
            channels = [NotificationChannel.PUSH]
        
        logs = []
        for user_id in user_ids:
            for channel in channels:
                log = await self.send_notification(
                    user_id, title, body, channel, **kwargs
                )
                logs.append(log)
        
        return logs
    
    async def _send_push(
        self,
        user_id: str,
        title: str,
        body: str,
        data: Optional[Dict] = None
    ) -> bool:
        """Send push notification via FCM"""
        # Get active device tokens
        tokens = self.db.query(DeviceToken).filter(
            DeviceToken.user_id == user_id,
            DeviceToken.active == True
        ).all()
        
        if not tokens:
            logger.warning(f"No active device tokens for user {user_id}")
            return False
        
        # TODO: Implement actual FCM sending
        # For now, simulate success
        logger.info(f"[MOCK] Push notification sent to {len(tokens)} devices: {title}")
        
        """
        # Production FCM implementation:
        from firebase_admin import messaging
        
        messages = []
        for token in tokens:
            message = messaging.Message(
                notification=messaging.Notification(
                    title=title,
                    body=body,
                ),
                data=data or {},
                token=token.token,
            )
            messages.append(message)
        
        # Send batch
        response = messaging.send_all(messages)
        return response.success_count > 0
        """
        
        return True
    
    async def _send_sms(self, user_id: str, message: str) -> bool:
        """Send SMS via Twilio"""
        user = self.db.query(User).filter(User.id == user_id).first()
        
        if not user or not user.phone:
            logger.warning(f"No phone number for user {user_id}")
            return False
        
        # TODO: Implement actual Twilio sending
        logger.info(f"[MOCK] SMS sent to {user.phone}: {message[:50]}...")
        
        """
        # Production Twilio implementation:
        from twilio.rest import Client
        from app.config import get_settings
        
        settings = get_settings()
        client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
        
        msg = client.messages.create(
            body=message,
            from_=settings.twilio_phone_number,
            to=user.phone
        )
        
        return msg.sid is not None
        """
        
        return True
    
    async def _send_email(
        self,
        user_id: str,
        subject: str,
        body: str
    ) -> bool:
        """Send email via SMTP"""
        user = self.db.query(User).filter(User.id == user_id).first()
        
        if not user or not user.email:
            logger.warning(f"No email for user {user_id}")
            return False
        
        # TODO: Implement actual SMTP sending
        logger.info(f"[MOCK] Email sent to {user.email}: {subject}")
        
        """
        # Production SMTP implementation:
        import aiosmtplib
        from email.message import EmailMessage
        from app.config import get_settings
        
        settings = get_settings()
        
        message = EmailMessage()
        message["From"] = settings.smtp_username
        message["To"] = user.email
        message["Subject"] = subject
        message.set_content(body)
        
        await aiosmtplib.send(
            message,
            hostname=settings.smtp_host,
            port=settings.smtp_port,
            username=settings.smtp_username,
            password=settings.smtp_password,
            use_tls=True
        )
        
        return True
        """
        
        return True
    
    async def send_medication_reminder(
        self,
        user_id: str,
        medication_name: str,
        dosage: str,
        alarm_instance_id: str
    ):
        """Send medication reminder notification"""
        title = "💊 Medication Reminder"
        body = f"Time to take {medication_name} ({dosage})"
        
        return await self.send_notification(
            user_id=user_id,
            title=title,
            body=body,
            channel=NotificationChannel.PUSH,
            alarm_instance_id=alarm_instance_id,
            data={
                "type": "medication_reminder",
                "medication": medication_name,
                "dosage": dosage,
                "alarm_instance_id": str(alarm_instance_id)
            }
        )
    
    async def send_missed_dose_alert(
        self,
        caregiver_ids: List[str],
        patient_name: str,
        medication_name: str,
        missed_time: datetime
    ):
        """Send missed dose alert to caregivers"""
        title = "⚠️ Missed Medication Alert"
        body = f"{patient_name} missed {medication_name} at {missed_time.strftime('%H:%M')}"
        
        logs = []
        for caregiver_id in caregiver_ids:
            # Try push first, then SMS as escalation
            push_log = await self.send_notification(
                user_id=caregiver_id,
                title=title,
                body=body,
                channel=NotificationChannel.PUSH,
                data={
                    "type": "missed_dose_alert",
                    "patient": patient_name,
                    "medication": medication_name
                }
            )
            logs.append(push_log)
            
            # If push fails, try SMS
            if push_log.status == NotificationStatus.FAILED:
                sms_log = await self.send_notification(
                    user_id=caregiver_id,
                    title=title,
                    body=body,
                    channel=NotificationChannel.SMS
                )
                logs.append(sms_log)
        
        return logs


def get_notification_service(db: Session) -> NotificationService:
    """Factory function to get notification service"""
    return NotificationService(db)

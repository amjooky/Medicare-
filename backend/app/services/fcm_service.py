"""
Firebase Cloud Messaging Service
Sends push notifications to Flutter mobile app
"""
import logging
import os
from typing import Optional, Dict, Any
from firebase_admin import credentials, messaging, initialize_app
from sqlalchemy.orm import Session
from ..models import User, DeviceToken
from ..config import get_settings

logger = logging.getLogger(__name__)

# Initialize Firebase Admin SDK
_firebase_initialized = False

def initialize_firebase():
    """Initialize Firebase Admin SDK"""
    global _firebase_initialized
    
    if _firebase_initialized:
        return
    
    try:
        settings = get_settings()
        
        # Option 1: Using service account JSON file
        if settings.firebase_credentials_path:
            creds_path = settings.firebase_credentials_path
            if os.path.exists(creds_path):
                cred = credentials.Certificate(creds_path)
                initialize_app(cred)
                logger.info("✅ Firebase initialized with service account")
                _firebase_initialized = True
                return
            else:
                logger.error(f"❌ Firebase credentials file not found: {creds_path}")
        
        # Option 2: Using server key (legacy - will work for now)
        if settings.fcm_server_key:
            # Note: firebase-admin SDK doesn't directly use server key
            # We'll use it via HTTP requests if needed
            logger.warning("⚠️ FCM_SERVER_KEY found but firebase-admin requires service account JSON")
            logger.info("Please download service account JSON from Firebase Console")
            return
        
        logger.warning("⚠️ Firebase not initialized - no credentials found")
        logger.info("Set FIREBASE_CREDENTIALS_PATH in .env to enable push notifications")
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize Firebase: {e}")


def send_notification_to_user(
    user_id: str,
    title: str,
    body: str,
    data: Optional[Dict[str, str]] = None,
    db: Optional[Session] = None
) -> bool:
    """
    Send push notification to a specific user using their FCM token
    
    Args:
        user_id: Target user's ID
        title: Notification title
        body: Notification body
        data: Additional data payload
        db: Database session (optional - if provided, will fetch user's token)
    
    Returns:
        bool: True if sent successfully
    """
    if not _firebase_initialized:
        logger.warning("Firebase not initialized - skipping notification")
        return False
    
    try:
        # Get user's device token from database
        if db:
            device_token = db.query(DeviceToken).filter(
                DeviceToken.user_id == user_id,
                DeviceToken.is_active == True
            ).first()
            
            if not device_token:
                logger.warning(f"No active device token found for user {user_id}")
                return False
            
            token = device_token.token
        else:
            logger.warning("No database session provided - cannot fetch token")
            return False
        
        # Build message
        message = messaging.Message(
            notification=messaging.Notification(
                title=title,
                body=body,
            ),
            data=data or {},
            token=token,
            android=messaging.AndroidConfig(
                priority='high',
                notification=messaging.AndroidNotification(
                    sound='default',
                    channel_id='prescriptions'
                )
            )
        )
        
        # Send message
        response = messaging.send(message)
        logger.info(f"✅ Notification sent to user {user_id}: {response}")
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to send notification to user {user_id}: {e}")
        return False


def send_notification_to_topic(
    topic: str,
    title: str,
    body: str,
    data: Optional[Dict[str, str]] = None
) -> bool:
    """
    Send push notification to a topic
    
    Args:
        topic: Topic name (e.g., 'user_123')
        title: Notification title
        body: Notification body
        data: Additional data payload
    
    Returns:
        bool: True if sent successfully
    """
    if not _firebase_initialized:
        logger.warning("Firebase not initialized - skipping notification")
        return False
    
    try:
        # Build message
        message = messaging.Message(
            notification=messaging.Notification(
                title=title,
                body=body,
            ),
            data=data or {},
            topic=topic,
            android=messaging.AndroidConfig(
                priority='high',
                notification=messaging.AndroidNotification(
                    sound='default',
                    channel_id='prescriptions'
                )
            )
        )
        
        # Send message
        response = messaging.send(message)
        logger.info(f"✅ Notification sent to topic {topic}: {response}")
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to send notification to topic {topic}: {e}")
        return False


def notify_prescription_created(
    elder_id: str,
    prescription_id: str,
    medicine_name: str,
    db: Session
) -> bool:
    """
    Notify elder when doctor creates a new prescription
    
    Args:
        elder_id: Elder user ID
        prescription_id: Created prescription ID
        medicine_name: Name of the medicine
        db: Database session
    
    Returns:
        bool: True if sent successfully
    """
    return send_notification_to_user(
        user_id=elder_id,
        title="New Medication Prescribed",
        body=f"Your doctor prescribed {medicine_name}",
        data={
            "type": "prescription_update",
            "prescription_id": prescription_id,
            "action": "created"
        },
        db=db
    )


def notify_prescription_updated(
    elder_id: str,
    prescription_id: str,
    medicine_name: str,
    db: Session
) -> bool:
    """
    Notify elder when doctor updates a prescription
    
    Args:
        elder_id: Elder user ID
        prescription_id: Updated prescription ID
        medicine_name: Name of the medicine
        db: Database session
    
    Returns:
        bool: True if sent successfully
    """
    return send_notification_to_user(
        user_id=elder_id,
        title="Medication Updated",
        body=f"Your {medicine_name} prescription was updated",
        data={
            "type": "prescription_update",
            "prescription_id": prescription_id,
            "action": "updated"
        },
        db=db
    )


def notify_prescription_deleted(
    elder_id: str,
    prescription_id: str,
    medicine_name: str,
    db: Session
) -> bool:
    """
    Notify elder when doctor deletes a prescription
    
    Args:
        elder_id: Elder user ID
        prescription_id: Deleted prescription ID
        medicine_name: Name of the medicine
        db: Database session
    
    Returns:
        bool: True if sent successfully
    """
    return send_notification_to_user(
        user_id=elder_id,
        title="Medication Removed",
        body=f"Your {medicine_name} prescription was removed",
        data={
            "type": "prescription_update",
            "prescription_id": prescription_id,
            "action": "deleted"
        },
        db=db
    )

"""
Alerts API - Manage alerts for missed doses and notifications
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
from datetime import datetime

from app.database import get_db
from app.models import Alert, AlertType, AlertPriority, User, UserRole, Relationship, RelationshipStatus
from app.auth import get_current_user
from pydantic import BaseModel, Field


# Schemas
class AlertCreate(BaseModel):
    alert_type: AlertType
    priority: AlertPriority
    title: str = Field(..., max_length=255)
    message: str
    elder_id: UUID
    recipients: list = Field(..., description="List of {user_id, role, channels}")
    alarm_instance_id: Optional[UUID] = None
    prescription_id: Optional[UUID] = None


class AlertResponse(BaseModel):
    id: UUID
    alert_type: AlertType
    priority: AlertPriority
    title: str
    message: str
    elder_id: UUID
    recipients: list
    alarm_instance_id: Optional[UUID]
    prescription_id: Optional[UUID]
    sent_at: Optional[datetime]
    acknowledged_at: Optional[datetime]
    acknowledged_by: Optional[UUID]
    escalation_level: int
    next_escalation_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class AlertStats(BaseModel):
    total_alerts: int
    unacknowledged: int
    acknowledged: int
    missed_dose_alerts: int
    high_priority: int


router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.post("/", response_model=AlertResponse, status_code=status.HTTP_201_CREATED)
async def create_alert(
    alert: AlertCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new alert
    
    Typically called by the system when missed doses are detected,
    but can also be manually created by doctors/tutors
    """
    # Only doctors, tutors, or admins can create alerts
    if current_user.role not in [UserRole.DOCTOR, UserRole.TUTOR, UserRole.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only doctors, tutors, or admins can create alerts"
        )
    
    # Verify user has relationship with elder (except admin)
    if current_user.role != UserRole.ADMIN:
        relationship = db.query(Relationship).filter(
            Relationship.elder_id == alert.elder_id,
            Relationship.caregiver_id == current_user.id,
            Relationship.status == RelationshipStatus.ACTIVE
        ).first()
        
        if not relationship:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have an active relationship with this elder"
            )
    
    # Create alert
    db_alert = Alert(
        alert_type=alert.alert_type,
        priority=alert.priority,
        title=alert.title,
        message=alert.message,
        elder_id=alert.elder_id,
        recipients=alert.recipients,
        alarm_instance_id=alert.alarm_instance_id,
        prescription_id=alert.prescription_id
    )
    
    db.add(db_alert)
    db.commit()
    db.refresh(db_alert)
    
    # TODO: Trigger notification sending
    # from app.services.notification_service import get_notification_service
    # notification_service = get_notification_service(db)
    # await notification_service.send_alert_notifications(db_alert)
    
    return db_alert


@router.get("/", response_model=List[AlertResponse])
def list_alerts(
    elder_id: Optional[UUID] = None,
    alert_type: Optional[AlertType] = None,
    unacknowledged_only: bool = False,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List alerts
    
    - Tutors/Doctors see alerts for their patients
    - Elders see their own alerts
    - Admins see all
    """
    query = db.query(Alert)
    
    if current_user.role == UserRole.ELDER:
        # Elders see only their own alerts
        query = query.filter(Alert.elder_id == current_user.id)
        
    elif current_user.role in [UserRole.TUTOR, UserRole.DOCTOR]:
        # Get all elders they have relationships with
        relationships = db.query(Relationship).filter(
            Relationship.caregiver_id == current_user.id,
            Relationship.status == RelationshipStatus.ACTIVE
        ).all()
        elder_ids = [r.elder_id for r in relationships]
        
        if elder_id:
            # Verify they have relationship with requested elder
            if elder_id not in elder_ids:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You do not have access to this elder's alerts"
                )
            query = query.filter(Alert.elder_id == elder_id)
        else:
            query = query.filter(Alert.elder_id.in_(elder_ids))
    
    # Apply filters
    if alert_type:
        query = query.filter(Alert.alert_type == alert_type)
    
    if unacknowledged_only:
        query = query.filter(Alert.acknowledged_at.is_(None))
    
    alerts = query.order_by(Alert.created_at.desc()).offset(skip).limit(limit).all()
    return alerts


@router.get("/stats", response_model=AlertStats)
def get_alert_stats(
    elder_id: Optional[UUID] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get alert statistics"""
    query = db.query(Alert)
    
    # Apply permissions
    if current_user.role == UserRole.ELDER:
        query = query.filter(Alert.elder_id == current_user.id)
    elif current_user.role in [UserRole.TUTOR, UserRole.DOCTOR]:
        relationships = db.query(Relationship).filter(
            Relationship.caregiver_id == current_user.id,
            Relationship.status == RelationshipStatus.ACTIVE
        ).all()
        elder_ids = [r.elder_id for r in relationships]
        
        if elder_id:
            if elder_id not in elder_ids:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
            query = query.filter(Alert.elder_id == elder_id)
        else:
            query = query.filter(Alert.elder_id.in_(elder_ids))
    
    all_alerts = query.all()
    
    return AlertStats(
        total_alerts=len(all_alerts),
        unacknowledged=len([a for a in all_alerts if a.acknowledged_at is None]),
        acknowledged=len([a for a in all_alerts if a.acknowledged_at is not None]),
        missed_dose_alerts=len([a for a in all_alerts if a.alert_type == AlertType.MISSED_DOSE]),
        high_priority=len([a for a in all_alerts if a.priority == AlertPriority.HIGH or a.priority == AlertPriority.URGENT])
    )


@router.get("/{alert_id}", response_model=AlertResponse)
def get_alert(
    alert_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get alert by ID"""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found"
        )
    
    # Permission check
    if current_user.role == UserRole.ELDER:
        if alert.elder_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    elif current_user.role in [UserRole.TUTOR, UserRole.DOCTOR]:
        relationship = db.query(Relationship).filter(
            Relationship.elder_id == alert.elder_id,
            Relationship.caregiver_id == current_user.id,
            Relationship.status == RelationshipStatus.ACTIVE
        ).first()
        if not relationship:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    
    return alert


@router.post("/{alert_id}/acknowledge", response_model=AlertResponse)
async def acknowledge_alert(
    alert_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Acknowledge an alert (mark as handled)
    
    Can be done by tutors, doctors, or the system
    """
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found"
        )
    
    # Permission check
    if current_user.role in [UserRole.TUTOR, UserRole.DOCTOR]:
        relationship = db.query(Relationship).filter(
            Relationship.elder_id == alert.elder_id,
            Relationship.caregiver_id == current_user.id,
            Relationship.status == RelationshipStatus.ACTIVE
        ).first()
        if not relationship:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    elif current_user.role == UserRole.ELDER:
        if alert.elder_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    
    # Acknowledge
    alert.acknowledged_at = datetime.utcnow()
    alert.acknowledged_by = current_user.id
    
    db.commit()
    db.refresh(alert)
    
    return alert


@router.delete("/{alert_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_alert(
    alert_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete an alert (Admin only)"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can delete alerts"
        )
    
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found"
        )
    
    db.delete(alert)
    db.commit()
    return None

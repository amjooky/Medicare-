from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID
from datetime import datetime
from app.database import get_db
from app.models import User, AlarmInstance, Alarm, UserRole, InstanceStatus
from app.schemas import AlarmInstanceCreate, AlarmInstanceAcknowledge, AlarmInstanceSkip, AlarmInstanceResponse
from app.auth import get_current_user, get_current_elder

router = APIRouter(prefix="/alarm-instances", tags=["Alarm Instances"])


@router.post("/", response_model=AlarmInstanceResponse, status_code=status.HTTP_201_CREATED)
def create_alarm_instance(
    instance_data: AlarmInstanceCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new alarm instance"""
    
    alarm = db.query(Alarm).filter(Alarm.id == instance_data.alarm_id).first()
    if not alarm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alarm not found"
        )
    
    # Authorization check
    if alarm.creator_id != current_user.id and alarm.elder_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to create instance for this alarm"
        )
    
    instance = AlarmInstance(
        alarm_id=instance_data.alarm_id,
        elder_id=alarm.elder_id,
        scheduled_at=instance_data.scheduled_at,
        scheduled_timezone=instance_data.scheduled_timezone,
        metadata=instance_data.metadata,
        status=InstanceStatus.SCHEDULED
    )
    
    db.add(instance)
    db.commit()
    db.refresh(instance)
    
    return instance


@router.get("/", response_model=List[AlarmInstanceResponse])
def list_alarm_instances(
    alarm_id: UUID = None,
    elder_id: UUID = None,
    status: InstanceStatus = None,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List alarm instances"""
    
    query = db.query(AlarmInstance)
    
    if current_user.role == UserRole.ELDER:
        query = query.filter(AlarmInstance.elder_id == current_user.id)
    
    if alarm_id:
        query = query.filter(AlarmInstance.alarm_id == alarm_id)
    
    if elder_id and current_user.role != UserRole.ELDER:
        query = query.filter(AlarmInstance.elder_id == elder_id)
    
    if status:
        query = query.filter(AlarmInstance.status == status)
    
    instances = query.order_by(AlarmInstance.scheduled_at.desc()).offset(skip).limit(limit).all()
    return instances


@router.get("/{instance_id}", response_model=AlarmInstanceResponse)
def get_alarm_instance(
    instance_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get alarm instance by ID"""
    
    instance = db.query(AlarmInstance).filter(AlarmInstance.id == instance_id).first()
    if not instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alarm instance not found"
        )
    
    # Authorization
    if current_user.role == UserRole.ELDER and instance.elder_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this alarm instance"
        )
    
    return instance


@router.post("/{instance_id}/acknowledge", response_model=AlarmInstanceResponse)
def acknowledge_alarm_instance(
    instance_id: UUID,
    ack_data: AlarmInstanceAcknowledge,
    current_user: User = Depends(get_current_elder),
    db: Session = Depends(get_db)
):
    """Acknowledge an alarm instance (Elder only)"""
    
    instance = db.query(AlarmInstance).filter(AlarmInstance.id == instance_id).first()
    if not instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alarm instance not found"
        )
    
    # Only the elder can acknowledge their own alarms
    if instance.elder_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to acknowledge this alarm"
        )
    
    # Check if already acknowledged
    if instance.status == InstanceStatus.ACKNOWLEDGED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Alarm already acknowledged"
        )
    
    # Calculate delay
    now = datetime.utcnow()
    delay_seconds = int((now - instance.scheduled_at).total_seconds())
    
    instance.status = InstanceStatus.ACKNOWLEDGED
    instance.acknowledged_at = now
    instance.acknowledgment_delay_seconds = delay_seconds
    instance.acknowledgment_location = ack_data.acknowledgment_location
    instance.notes = ack_data.notes
    
    db.commit()
    db.refresh(instance)
    
    return instance


@router.post("/{instance_id}/skip", response_model=AlarmInstanceResponse)
def skip_alarm_instance(
    instance_id: UUID,
    skip_data: AlarmInstanceSkip,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Skip an alarm instance (Doctor/Tutor/Elder)"""
    
    instance = db.query(AlarmInstance).filter(AlarmInstance.id == instance_id).first()
    if not instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alarm instance not found"
        )
    
    # Authorization
    alarm = db.query(Alarm).filter(Alarm.id == instance.alarm_id).first()
    if alarm.elder_id != current_user.id and alarm.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to skip this alarm"
        )
    
    instance.status = InstanceStatus.SKIPPED
    instance.skipped_at = datetime.utcnow()
    instance.skipped_by = current_user.id
    instance.notes = skip_data.reason
    
    db.commit()
    db.refresh(instance)
    
    return instance

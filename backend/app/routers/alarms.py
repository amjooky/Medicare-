from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID
from app.database import get_db
from app.models import User, Alarm, Relationship, RelationshipStatus, UserRole, CreatorRole, AlarmStatus
from app.schemas import AlarmCreate, AlarmUpdate, AlarmResponse
from app.auth import get_current_user

router = APIRouter(prefix="/alarms", tags=["Alarms"])


@router.post("/", response_model=AlarmResponse, status_code=status.HTTP_201_CREATED)
def create_alarm(
    alarm_data: AlarmCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new alarm (Doctor/Tutor for elder, or Elder for self)"""
    
    # Verify elder exists
    elder = db.query(User).filter(User.id == alarm_data.elder_id).first()
    if not elder or elder.role != UserRole.ELDER:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Elder not found"
        )
    
    # Authorization check
    if current_user.role in [UserRole.DOCTOR, UserRole.TUTOR]:
        # Verify relationship
        relationship = db.query(Relationship).filter(
            Relationship.caregiver_id == current_user.id,
            Relationship.elder_id == alarm_data.elder_id,
            Relationship.status == RelationshipStatus.ACTIVE
        ).first()
        if not relationship:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No active relationship with this elder"
            )
        creator_role = CreatorRole.DOCTOR if current_user.role == UserRole.DOCTOR else CreatorRole.TUTOR
    elif current_user.role == UserRole.ELDER:
        # Elders can only create alarms for themselves
        if current_user.id != alarm_data.elder_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot create alarm for another elder"
            )
        creator_role = CreatorRole.ELDER
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to create alarms"
        )
    
    # Create alarm
    alarm = Alarm(
        elder_id=alarm_data.elder_id,
        creator_id=current_user.id,
        creator_role=creator_role,
        prescription_id=alarm_data.prescription_id,
        label=alarm_data.label,
        description=alarm_data.description,
        time=alarm_data.time,
        recurrence_rule=alarm_data.recurrence_rule,
        voice_message_url=alarm_data.voice_message_url,
        voice_duration_seconds=alarm_data.voice_duration_seconds,
        acknowledgment_window_minutes=alarm_data.acknowledgment_window_minutes,
        require_location=alarm_data.require_location,
        metadata=alarm_data.metadata,
        status=AlarmStatus.ACTIVE
    )
    
    db.add(alarm)
    db.commit()
    db.refresh(alarm)
    
    return alarm


@router.get("/", response_model=List[AlarmResponse])
def list_alarms(
    elder_id: UUID = None,
    status: AlarmStatus = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List alarms (filtered by role)"""
    
    query = db.query(Alarm)
    
    if current_user.role == UserRole.ELDER:
        query = query.filter(Alarm.elder_id == current_user.id)
    elif current_user.role in [UserRole.DOCTOR, UserRole.TUTOR]:
        # Get elders they care for
        elder_ids = db.query(Relationship.elder_id).filter(
            Relationship.caregiver_id == current_user.id,
            Relationship.status == RelationshipStatus.ACTIVE
        ).all()
        elder_ids = [e[0] for e in elder_ids]
        query = query.filter(Alarm.elder_id.in_(elder_ids))
    
    if elder_id:
        query = query.filter(Alarm.elder_id == elder_id)
    
    if status:
        query = query.filter(Alarm.status == status)
    
    alarms = query.all()
    return alarms


@router.get("/{alarm_id}", response_model=AlarmResponse)
def get_alarm(
    alarm_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get alarm by ID"""
    
    alarm = db.query(Alarm).filter(Alarm.id == alarm_id).first()
    if not alarm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alarm not found"
        )
    
    # Authorization check
    if current_user.role == UserRole.ELDER and alarm.elder_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this alarm"
        )
    elif current_user.role in [UserRole.DOCTOR, UserRole.TUTOR]:
        relationship = db.query(Relationship).filter(
            Relationship.caregiver_id == current_user.id,
            Relationship.elder_id == alarm.elder_id,
            Relationship.status == RelationshipStatus.ACTIVE
        ).first()
        if not relationship:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to view this alarm"
            )
    
    return alarm


@router.patch("/{alarm_id}", response_model=AlarmResponse)
def update_alarm(
    alarm_id: UUID,
    alarm_update: AlarmUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update alarm (creator or elder can update)"""
    
    alarm = db.query(Alarm).filter(Alarm.id == alarm_id).first()
    if not alarm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alarm not found"
        )
    
    # Authorization: creator or the elder can update
    if alarm.creator_id != current_user.id and alarm.elder_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this alarm"
        )
    
    # Update fields
    update_data = alarm_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(alarm, field, value)
    
    db.commit()
    db.refresh(alarm)
    
    return alarm


@router.delete("/{alarm_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_alarm(
    alarm_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete alarm"""
    
    alarm = db.query(Alarm).filter(Alarm.id == alarm_id).first()
    if not alarm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alarm not found"
        )
    
    if alarm.creator_id != current_user.id and alarm.elder_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this alarm"
        )
    
    db.delete(alarm)
    db.commit()
    return None

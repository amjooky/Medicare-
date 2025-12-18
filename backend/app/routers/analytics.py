"""
Analytics API - Adherence tracking and reporting
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
from typing import List
from uuid import UUID
from datetime import datetime, timedelta, date

from app.database import get_db
from app.models import (
    AlarmInstance, InstanceStatus, User, UserRole, Alarm,
    Prescription, Relationship, RelationshipStatus
)
from app.auth import get_current_user
from pydantic import BaseModel


# Schemas
class TodayMedicationItem(BaseModel):
    alarm_instance_id: UUID
    alarm_id: UUID
    scheduled_at: datetime
    medication_name: str
    dosage: str
    instructions: str | None
    status: InstanceStatus
    acknowledged_at: datetime | None
    voice_message_url: str | None
    can_acknowledge: bool

    class Config:
        from_attributes = True


class AdherenceStats(BaseModel):
    total_doses: int
    acknowledged_doses: int
    missed_doses: int
    adherence_rate: float  # Percentage
    current_streak: int  # Days
    longest_streak: int  # Days


class DailyAdherence(BaseModel):
    date: date
    total_doses: int
    acknowledged: int
    missed: int
    rate: float


router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/today", response_model=List[TodayMedicationItem])
def get_today_schedule(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get today's medication schedule for elder
    
    Shows all scheduled medications for today with their status
    """
    if current_user.role != UserRole.ELDER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only elders can view their schedule"
        )
    
    # Get today's date range
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)
    
    # Query alarm instances for today
    instances = db.query(AlarmInstance).join(Alarm).filter(
        AlarmInstance.elder_id == current_user.id,
        AlarmInstance.scheduled_at >= today_start,
        AlarmInstance.scheduled_at < today_end
    ).order_by(AlarmInstance.scheduled_at).all()
    
    result = []
    for instance in instances:
        alarm = instance.alarm
        
        # Get medication info from prescription if available
        medication_name = alarm.label
        dosage = ""
        instructions = alarm.description
        
        if alarm.prescription:
            medication_name = alarm.prescription.medicine_name
            dosage = alarm.prescription.dosage
            instructions = alarm.prescription.instructions
        
        # Determine if can acknowledge (only if scheduled time has passed)
        can_acknowledge = (
            instance.status in [InstanceStatus.SCHEDULED, InstanceStatus.TRIGGERED] and
            instance.scheduled_at <= datetime.utcnow()
        )
        
        result.append(TodayMedicationItem(
            alarm_instance_id=instance.id,
            alarm_id=instance.alarm_id,
            scheduled_at=instance.scheduled_at,
            medication_name=medication_name,
            dosage=dosage,
            instructions=instructions,
            status=instance.status,
            acknowledged_at=instance.acknowledged_at,
            voice_message_url=alarm.voice_message_url,
            can_acknowledge=can_acknowledge
        ))
    
    return result


@router.get("/upcoming", response_model=List[TodayMedicationItem])
def get_upcoming_medications(
    hours: int = Query(default=24, ge=1, le=168),  # 1 hour to 1 week
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get upcoming medications for the next N hours
    """
    if current_user.role != UserRole.ELDER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only elders can view their schedule"
        )
    
    now = datetime.utcnow()
    end_time = now + timedelta(hours=hours)
    
    instances = db.query(AlarmInstance).join(Alarm).filter(
        AlarmInstance.elder_id == current_user.id,
        AlarmInstance.scheduled_at >= now,
        AlarmInstance.scheduled_at <= end_time,
        AlarmInstance.status.in_([InstanceStatus.SCHEDULED, InstanceStatus.TRIGGERED])
    ).order_by(AlarmInstance.scheduled_at).limit(50).all()
    
    result = []
    for instance in instances:
        alarm = instance.alarm
        medication_name = alarm.label
        dosage = ""
        instructions = alarm.description
        
        if alarm.prescription:
            medication_name = alarm.prescription.medicine_name
            dosage = alarm.prescription.dosage
            instructions = alarm.prescription.instructions
        
        result.append(TodayMedicationItem(
            alarm_instance_id=instance.id,
            alarm_id=instance.alarm_id,
            scheduled_at=instance.scheduled_at,
            medication_name=medication_name,
            dosage=dosage,
            instructions=instructions,
            status=instance.status,
            acknowledged_at=instance.acknowledged_at,
            voice_message_url=alarm.voice_message_url,
            can_acknowledge=False  # Future doses can't be acknowledged yet
        ))
    
    return result


@router.get("/adherence/{elder_id}", response_model=AdherenceStats)
def get_adherence_stats(
    elder_id: UUID,
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get adherence statistics for an elder
    
    Available to: Elders (own data), Tutors, Doctors (their patients)
    """
    # Permission check
    if current_user.role == UserRole.ELDER:
        if current_user.id != elder_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    elif current_user.role in [UserRole.TUTOR, UserRole.DOCTOR]:
        # Verify relationship
        relationship = db.query(Relationship).filter(
            Relationship.elder_id == elder_id,
            Relationship.caregiver_id == current_user.id,
            Relationship.status == RelationshipStatus.ACTIVE
        ).first()
        if not relationship:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    else:
        # Admin can see all
        if current_user.role != UserRole.ADMIN:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    
    # Calculate date range
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)
    
    # Get all instances in range
    instances = db.query(AlarmInstance).filter(
        AlarmInstance.elder_id == elder_id,
        AlarmInstance.scheduled_at >= start_date,
        AlarmInstance.scheduled_at <= end_date
    ).all()
    
    total_doses = len(instances)
    acknowledged_doses = len([i for i in instances if i.status == InstanceStatus.ACKNOWLEDGED])
    missed_doses = len([i for i in instances if i.status == InstanceStatus.MISSED])
    
    adherence_rate = (acknowledged_doses / total_doses * 100) if total_doses > 0 else 0.0
    
    # Calculate streaks
    current_streak = _calculate_current_streak(db, elder_id)
    longest_streak = _calculate_longest_streak(db, elder_id, days)
    
    return AdherenceStats(
        total_doses=total_doses,
        acknowledged_doses=acknowledged_doses,
        missed_doses=missed_doses,
        adherence_rate=round(adherence_rate, 2),
        current_streak=current_streak,
        longest_streak=longest_streak
    )


@router.get("/adherence/{elder_id}/daily", response_model=List[DailyAdherence])
def get_daily_adherence(
    elder_id: UUID,
    days: int = Query(default=30, ge=1, le=90),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get daily adherence breakdown"""
    # Same permission check as get_adherence_stats
    if current_user.role == UserRole.ELDER:
        if current_user.id != elder_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    elif current_user.role in [UserRole.TUTOR, UserRole.DOCTOR]:
        relationship = db.query(Relationship).filter(
            Relationship.elder_id == elder_id,
            Relationship.caregiver_id == current_user.id,
            Relationship.status == RelationshipStatus.ACTIVE
        ).first()
        if not relationship:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    
    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=days)
    
    daily_stats = []
    current_date = start_date
    
    while current_date <= end_date:
        day_start = datetime.combine(current_date, datetime.min.time())
        day_end = day_start + timedelta(days=1)
        
        instances = db.query(AlarmInstance).filter(
            AlarmInstance.elder_id == elder_id,
            AlarmInstance.scheduled_at >= day_start,
            AlarmInstance.scheduled_at < day_end
        ).all()
        
        total = len(instances)
        acknowledged = len([i for i in instances if i.status == InstanceStatus.ACKNOWLEDGED])
        missed = len([i for i in instances if i.status == InstanceStatus.MISSED])
        rate = (acknowledged / total * 100) if total > 0 else 0.0
        
        daily_stats.append(DailyAdherence(
            date=current_date,
            total_doses=total,
            acknowledged=acknowledged,
            missed=missed,
            rate=round(rate, 2)
        ))
        
        current_date += timedelta(days=1)
    
    return daily_stats


def _calculate_current_streak(db: Session, elder_id: UUID) -> int:
    """Calculate current consecutive days streak"""
    streak = 0
    current_date = datetime.utcnow().date()
    
    for i in range(365):  # Check up to 1 year
        day_start = datetime.combine(current_date - timedelta(days=i), datetime.min.time())
        day_end = day_start + timedelta(days=1)
        
        instances = db.query(AlarmInstance).filter(
            AlarmInstance.elder_id == elder_id,
            AlarmInstance.scheduled_at >= day_start,
            AlarmInstance.scheduled_at < day_end
        ).all()
        
        if not instances:
            continue
        
        # Check if all doses were acknowledged
        all_acknowledged = all(i.status == InstanceStatus.ACKNOWLEDGED for i in instances)
        
        if all_acknowledged:
            streak += 1
        else:
            break
    
    return streak


def _calculate_longest_streak(db: Session, elder_id: UUID, days: int) -> int:
    """Calculate longest streak in the given period"""
    longest = 0
    current_streak = 0
    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=days)
    current_date = start_date
    
    while current_date <= end_date:
        day_start = datetime.combine(current_date, datetime.min.time())
        day_end = day_start + timedelta(days=1)
        
        instances = db.query(AlarmInstance).filter(
            AlarmInstance.elder_id == elder_id,
            AlarmInstance.scheduled_at >= day_start,
            AlarmInstance.scheduled_at < day_end
        ).all()
        
        if instances and all(i.status == InstanceStatus.ACKNOWLEDGED for i in instances):
            current_streak += 1
            longest = max(longest, current_streak)
        else:
            current_streak = 0
        
        current_date += timedelta(days=1)
    
    return longest

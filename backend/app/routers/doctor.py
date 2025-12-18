from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func, case
from typing import List
from uuid import UUID
from datetime import datetime, timedelta
from app.database import get_db
from app.models import (
    User, UserRole, Relationship, RelationshipStatus, Prescription, 
    PrescriptionStatus, Alarm, AlarmStatus, AlarmInstance, InstanceStatus
)
from app.auth import get_current_doctor

router = APIRouter(prefix="/doctor", tags=["Doctor"])


@router.get("/stats")
def get_doctor_stats(
    current_user: User = Depends(get_current_doctor),
    db: Session = Depends(get_db)
):
    """Get doctor's overall statistics"""
    
    # Count total patients (active relationships)
    total_patients = db.query(Relationship).filter(
        Relationship.caregiver_id == current_user.id,
        Relationship.status == RelationshipStatus.ACTIVE
    ).count()
    
    # Get elder IDs for this doctor
    elder_ids_query = db.query(Relationship.elder_id).filter(
        Relationship.caregiver_id == current_user.id,
        Relationship.status == RelationshipStatus.ACTIVE
    )
    elder_ids = [e[0] for e in elder_ids_query.all()]
    
    # Count active prescriptions for these elders
    total_prescriptions = db.query(Prescription).filter(
        Prescription.doctor_id == current_user.id,
        Prescription.status == PrescriptionStatus.ACTIVE
    ).count()
    
    # Count total alarms for these elders
    total_alarms = db.query(Alarm).filter(
        Alarm.elder_id.in_(elder_ids),
        Alarm.status == AlarmStatus.ACTIVE
    ).count() if elder_ids else 0
    
    # Calculate adherence rate (last 7 days)
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    
    if elder_ids:
        total_instances = db.query(AlarmInstance).filter(
            AlarmInstance.elder_id.in_(elder_ids),
            AlarmInstance.scheduled_at >= seven_days_ago,
            AlarmInstance.status.in_([
                InstanceStatus.ACKNOWLEDGED,
                InstanceStatus.MISSED,
                InstanceStatus.SKIPPED
            ])
        ).count()
        
        acknowledged_instances = db.query(AlarmInstance).filter(
            AlarmInstance.elder_id.in_(elder_ids),
            AlarmInstance.scheduled_at >= seven_days_ago,
            AlarmInstance.status == InstanceStatus.ACKNOWLEDGED
        ).count()
        
        adherence_rate = round((acknowledged_instances / total_instances * 100), 1) if total_instances > 0 else 0.0
    else:
        adherence_rate = 0.0
    
    # Recent activity count
    recent_activity_count = db.query(AlarmInstance).filter(
        AlarmInstance.elder_id.in_(elder_ids) if elder_ids else False,
        AlarmInstance.updated_at >= seven_days_ago
    ).count()
    
    return {
        "total_patients": total_patients,
        "total_prescriptions": total_prescriptions,
        "total_alarms": total_alarms,
        "adherence_rate": adherence_rate,
        "recent_activity_count": recent_activity_count
    }


@router.get("/patients")
def get_doctor_patients(
    current_user: User = Depends(get_current_doctor),
    db: Session = Depends(get_db)
):
    """Get list of doctor's patients with statistics"""
    
    # Get active relationships
    relationships = db.query(Relationship).filter(
        Relationship.caregiver_id == current_user.id,
        Relationship.status == RelationshipStatus.ACTIVE
    ).all()
    
    patients = []
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    
    for rel in relationships:
        elder = rel.elder
        
        # Count active prescriptions
        active_prescriptions = db.query(Prescription).filter(
            Prescription.elder_id == elder.id,
            Prescription.status == PrescriptionStatus.ACTIVE
        ).count()
        
        # Calculate adherence rate
        total_instances = db.query(AlarmInstance).filter(
            AlarmInstance.elder_id == elder.id,
            AlarmInstance.scheduled_at >= seven_days_ago,
            AlarmInstance.status.in_([
                InstanceStatus.ACKNOWLEDGED,
                InstanceStatus.MISSED,
                InstanceStatus.SKIPPED
            ])
        ).count()
        
        acknowledged_instances = db.query(AlarmInstance).filter(
            AlarmInstance.elder_id == elder.id,
            AlarmInstance.scheduled_at >= seven_days_ago,
            AlarmInstance.status == InstanceStatus.ACKNOWLEDGED
        ).count()
        
        adherence_rate = round((acknowledged_instances / total_instances * 100), 1) if total_instances > 0 else 0.0
        
        # Get last activity
        last_instance = db.query(AlarmInstance).filter(
            AlarmInstance.elder_id == elder.id,
            AlarmInstance.acknowledged_at.isnot(None)
        ).order_by(AlarmInstance.acknowledged_at.desc()).first()
        
        last_active = last_instance.acknowledged_at if last_instance else None
        
        patients.append({
            "id": str(elder.id),
            "email": elder.email,
            "first_name": elder.first_name,
            "last_name": elder.last_name,
            "full_name": f"{elder.first_name} {elder.last_name}",
            "phone": elder.phone,
            "avatar_url": elder.avatar_url,
            "active_prescriptions": active_prescriptions,
            "adherence_rate": adherence_rate,
            "last_active": last_active.isoformat() if last_active else None,
            "relationship_since": rel.accepted_at.isoformat() if rel.accepted_at else rel.created_at.isoformat()
        })
    
    return patients


@router.get("/patients/{elder_id}/stats")
def get_patient_stats(
    elder_id: UUID,
    current_user: User = Depends(get_current_doctor),
    db: Session = Depends(get_db)
):
    """Get detailed statistics for a specific patient"""
    
    # Verify relationship
    relationship = db.query(Relationship).filter(
        Relationship.caregiver_id == current_user.id,
        Relationship.elder_id == elder_id,
        Relationship.status == RelationshipStatus.ACTIVE
    ).first()
    
    if not relationship:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No active relationship with this patient"
        )
    
    # Get elder
    elder = db.query(User).filter(User.id == elder_id).first()
    if not elder:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found"
        )
    
    # Count prescriptions by status
    active_prescriptions = db.query(Prescription).filter(
        Prescription.elder_id == elder_id,
        Prescription.status == PrescriptionStatus.ACTIVE
    ).count()
    
    total_prescriptions = db.query(Prescription).filter(
        Prescription.elder_id == elder_id
    ).count()
    
    # Count alarms
    active_alarms = db.query(Alarm).filter(
        Alarm.elder_id == elder_id,
        Alarm.status == AlarmStatus.ACTIVE
    ).count()
    
    # Calculate adherence rates for different periods
    now = datetime.utcnow()
    periods = {
        "today": timedelta(days=1),
        "week": timedelta(days=7),
        "month": timedelta(days=30)
    }
    
    adherence_stats = {}
    for period_name, period_delta in periods.items():
        start_date = now - period_delta
        
        total = db.query(AlarmInstance).filter(
            AlarmInstance.elder_id == elder_id,
            AlarmInstance.scheduled_at >= start_date,
            AlarmInstance.status.in_([
                InstanceStatus.ACKNOWLEDGED,
                InstanceStatus.MISSED,
                InstanceStatus.SKIPPED
            ])
        ).count()
        
        acknowledged = db.query(AlarmInstance).filter(
            AlarmInstance.elder_id == elder_id,
            AlarmInstance.scheduled_at >= start_date,
            AlarmInstance.status == InstanceStatus.ACKNOWLEDGED
        ).count()
        
        missed = db.query(AlarmInstance).filter(
            AlarmInstance.elder_id == elder_id,
            AlarmInstance.scheduled_at >= start_date,
            AlarmInstance.status == InstanceStatus.MISSED
        ).count()
        
        adherence_stats[period_name] = {
            "total": total,
            "acknowledged": acknowledged,
            "missed": missed,
            "rate": round((acknowledged / total * 100), 1) if total > 0 else 0.0
        }
    
    return {
        "patient": {
            "id": str(elder.id),
            "full_name": f"{elder.first_name} {elder.last_name}",
            "email": elder.email,
            "phone": elder.phone
        },
        "prescriptions": {
            "active": active_prescriptions,
            "total": total_prescriptions
        },
        "alarms": {
            "active": active_alarms
        },
        "adherence": adherence_stats
    }


@router.get("/patients/{elder_id}/activity")
def get_patient_activity(
    elder_id: UUID,
    days: int = 7,
    current_user: User = Depends(get_current_doctor),
    db: Session = Depends(get_db)
):
    """Get patient's recent activity"""
    
    # Verify relationship
    relationship = db.query(Relationship).filter(
        Relationship.caregiver_id == current_user.id,
        Relationship.elder_id == elder_id,
        Relationship.status == RelationshipStatus.ACTIVE
    ).first()
    
    if not relationship:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No active relationship with this patient"
        )
    
    # Get recent alarm instances
    start_date = datetime.utcnow() - timedelta(days=days)
    
    instances = db.query(AlarmInstance).filter(
        AlarmInstance.elder_id == elder_id,
        AlarmInstance.scheduled_at >= start_date
    ).order_by(AlarmInstance.scheduled_at.desc()).limit(50).all()
    
    activity = []
    for instance in instances:
        alarm = instance.alarm
        
        activity.append({
            "id": str(instance.id),
            "alarm_label": alarm.label if alarm else "Unknown",
            "scheduled_at": instance.scheduled_at.isoformat(),
            "status": instance.status.value,
            "acknowledged_at": instance.acknowledged_at.isoformat() if instance.acknowledged_at else None,
            "missed_at": instance.missed_at.isoformat() if instance.missed_at else None,
            "delay_seconds": instance.acknowledgment_delay_seconds,
            "notes": instance.notes
        })
    
    return activity


@router.get("/patients/{elder_id}/prescriptions")
def get_patient_prescriptions(
    elder_id: UUID,
    current_user: User = Depends(get_current_doctor),
    db: Session = Depends(get_db)
):
    """Get all prescriptions for a specific patient"""
    
    # Verify relationship
    relationship = db.query(Relationship).filter(
        Relationship.caregiver_id == current_user.id,
        Relationship.elder_id == elder_id,
        Relationship.status == RelationshipStatus.ACTIVE
    ).first()
    
    if not relationship:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No active relationship with this patient"
        )
    
    # Get prescriptions
    prescriptions = db.query(Prescription).filter(
        Prescription.elder_id == elder_id
    ).order_by(Prescription.created_at.desc()).all()
    
    return prescriptions


@router.get("/recent-activity")
def get_recent_activity(
    limit: int = 20,
    current_user: User = Depends(get_current_doctor),
    db: Session = Depends(get_db)
):
    """Get recent activity across all patients"""
    
    # Get elder IDs
    elder_ids_query = db.query(Relationship.elder_id).filter(
        Relationship.caregiver_id == current_user.id,
        Relationship.status == RelationshipStatus.ACTIVE
    )
    elder_ids = [e[0] for e in elder_ids_query.all()]
    
    if not elder_ids:
        return []
    
    # Get recent instances
    instances = db.query(AlarmInstance).filter(
        AlarmInstance.elder_id.in_(elder_ids)
    ).order_by(AlarmInstance.updated_at.desc()).limit(limit).all()
    
    activity = []
    for instance in instances:
        elder = instance.elder
        alarm = instance.alarm
        
        activity.append({
            "id": str(instance.id),
            "patient_name": f"{elder.first_name} {elder.last_name}",
            "patient_id": str(elder.id),
            "alarm_label": alarm.label if alarm else "Unknown",
            "scheduled_at": instance.scheduled_at.isoformat(),
            "status": instance.status.value,
            "acknowledged_at": instance.acknowledged_at.isoformat() if instance.acknowledged_at else None,
            "updated_at": instance.updated_at.isoformat() if instance.updated_at else None
        })
    
    return activity

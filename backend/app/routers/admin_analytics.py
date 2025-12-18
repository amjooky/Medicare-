from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_, case
from datetime import datetime, timedelta
from typing import Dict, Any, List
from app.database import get_db
from app.models import (
    User, UserRole, UserStatus, Alarm, AlarmStatus, AlarmInstance, InstanceStatus,
    Prescription, PrescriptionStatus, Alert, Relationship, Medication,
    NotificationLog, ManualConfirmation, VoiceMessage
)
from app.auth import get_current_user

router = APIRouter(prefix="/admin", tags=["Admin Analytics"])


def require_admin(current_user: User = Depends(get_current_user)):
    """Dependency to ensure user is admin"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user


@router.get("/dashboard/test")
def test_dashboard() -> Dict[str, Any]:
    """Test endpoint without auth"""
    return {"status": "ok", "message": "Dashboard endpoint working"}


@router.get("/dashboard/stats")
def get_dashboard_stats(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
) -> Dict[str, Any]:
    """Get comprehensive dashboard statistics"""
    
    # User statistics
    total_users = db.query(User).count()
    active_users = db.query(User).filter(User.status == UserStatus.ACTIVE).count()
    
    users_by_role = db.query(
        User.role,
        func.count(User.id).label('count')
    ).group_by(User.role).all()
    
    role_breakdown = {role.value: count for role, count in users_by_role}
    
    # Elders statistics
    total_elders = role_breakdown.get('elder', 0)
    
    # Alarm statistics
    total_alarms = db.query(Alarm).filter(Alarm.status == AlarmStatus.ACTIVE).count()
    
    # Alarm instances statistics (last 30 days)
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    
    alarm_instances_30d = db.query(AlarmInstance).filter(
        AlarmInstance.scheduled_at >= thirty_days_ago
    ).all()
    
    total_doses = len(alarm_instances_30d)
    taken_doses = len([ai for ai in alarm_instances_30d if ai.status == InstanceStatus.ACKNOWLEDGED])
    skipped_doses = len([ai for ai in alarm_instances_30d if ai.status == InstanceStatus.SKIPPED])
    missed_doses = len([ai for ai in alarm_instances_30d if ai.status == InstanceStatus.MISSED])
    pending_doses = len([ai for ai in alarm_instances_30d if ai.status in [InstanceStatus.SCHEDULED, InstanceStatus.TRIGGERED]])
    
    overall_adherence = (taken_doses / total_doses * 100) if total_doses > 0 else 0
    
    # Prescription statistics
    total_prescriptions = db.query(Prescription).count()
    active_prescriptions = db.query(Prescription).filter(
        Prescription.status == PrescriptionStatus.ACTIVE
    ).count()
    
    # Alert statistics
    total_alerts = db.query(Alert).count()
    unacknowledged_alerts = db.query(Alert).filter(
        Alert.acknowledged_at == None
    ).count()
    
    alerts_by_priority = db.query(
        Alert.priority,
        func.count(Alert.id).label('count')
    ).group_by(Alert.priority).all()
    
    # Relationship statistics
    total_relationships = db.query(Relationship).count()
    active_relationships = db.query(Relationship).filter(
        Relationship.status == 'active'
    ).count()
    
    # Medication statistics
    total_medications = db.query(Medication).count()
    
    # Voice messages
    total_voice_messages = db.query(VoiceMessage).count()
    
    # Manual confirmations (last 30 days)
    manual_confirmations_30d = db.query(ManualConfirmation).filter(
        ManualConfirmation.confirmed_at >= thirty_days_ago
    ).count()
    
    # Recent activity (last 7 days)
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    
    new_users_7d = db.query(User).filter(
        User.created_at >= seven_days_ago
    ).count()
    
    new_prescriptions_7d = db.query(Prescription).filter(
        Prescription.created_at >= seven_days_ago
    ).count()
    
    new_alerts_7d = db.query(Alert).filter(
        Alert.created_at >= seven_days_ago
    ).count()
    
    return {
        "overview": {
            "total_users": total_users,
            "active_users": active_users,
            "total_elders": total_elders,
            "total_doctors": role_breakdown.get('doctor', 0),
            "total_tutors": role_breakdown.get('tutor', 0),
            "total_admins": role_breakdown.get('admin', 0),
        },
        "alarms": {
            "total_active_alarms": total_alarms,
            "total_doses_30d": total_doses,
            "taken_doses_30d": taken_doses,
            "skipped_doses_30d": skipped_doses,
            "missed_doses_30d": missed_doses,
            "pending_doses_30d": pending_doses,
            "overall_adherence_30d": round(overall_adherence, 2)
        },
        "prescriptions": {
            "total_prescriptions": total_prescriptions,
            "active_prescriptions": active_prescriptions,
            "new_prescriptions_7d": new_prescriptions_7d
        },
        "alerts": {
            "total_alerts": total_alerts,
            "unacknowledged_alerts": unacknowledged_alerts,
            "new_alerts_7d": new_alerts_7d,
            "by_priority": {str(priority): count for priority, count in alerts_by_priority}
        },
        "relationships": {
            "total_relationships": total_relationships,
            "active_relationships": active_relationships
        },
        "medications": {
            "total_medications": total_medications
        },
        "engagement": {
            "total_voice_messages": total_voice_messages,
            "manual_confirmations_30d": manual_confirmations_30d,
            "new_users_7d": new_users_7d
        }
    }


@router.get("/dashboard/adherence-trends")
def get_adherence_trends(
    days: int = 30,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
) -> Dict[str, Any]:
    """Get daily adherence trends for the last N days"""
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Get all alarm instances in date range
    alarm_instances = db.query(AlarmInstance).filter(
        AlarmInstance.scheduled_at >= start_date
    ).all()
    
    # Group by date
    daily_stats = {}
    for ai in alarm_instances:
        date_key = ai.scheduled_at.date().isoformat()
        if date_key not in daily_stats:
            daily_stats[date_key] = {'total': 0, 'taken': 0, 'skipped': 0, 'missed': 0, 'pending': 0}
        
        daily_stats[date_key]['total'] += 1
        if ai.status == InstanceStatus.ACKNOWLEDGED:
            daily_stats[date_key]['taken'] += 1
        elif ai.status == InstanceStatus.SKIPPED:
            daily_stats[date_key]['skipped'] += 1
        elif ai.status == InstanceStatus.MISSED:
            daily_stats[date_key]['missed'] += 1
        elif ai.status in [InstanceStatus.SCHEDULED, InstanceStatus.TRIGGERED]:
            daily_stats[date_key]['pending'] += 1
    
    # Calculate adherence percentage for each day
    trends = []
    for date_str in sorted(daily_stats.keys()):
        stats = daily_stats[date_str]
        adherence = (stats['taken'] / stats['total'] * 100) if stats['total'] > 0 else 0
        trends.append({
            'date': date_str,
            'total': stats['total'],
            'taken': stats['taken'],
            'skipped': stats['skipped'],
            'missed': stats['missed'],
            'pending': stats['pending'],
            'adherence_rate': round(adherence, 2)
        })
    
    return {
        "period_days": days,
        "trends": trends
    }


@router.get("/users/list")
def get_all_users(
    role: str = None,
    status: str = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
) -> Dict[str, Any]:
    """Get list of all users with filters"""
    
    query = db.query(User)
    
    if role:
        query = query.filter(User.role == UserRole(role))
    
    if status:
        query = query.filter(User.status == UserStatus(status))
    
    total = query.count()
    users = query.offset(skip).limit(limit).all()
    
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "users": [
            {
                "id": str(user.id),
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "role": user.role.value,
                "status": user.status.value,
                "phone": user.phone,
                "created_at": user.created_at.isoformat() if user.created_at else None,
                "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None
            }
            for user in users
        ]
    }


@router.get("/elders/{elder_id}/details")
def get_elder_details(
    elder_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
) -> Dict[str, Any]:
    """Get detailed information about a specific elder"""
    
    elder = db.query(User).filter(
        User.id == elder_id,
        User.role == UserRole.ELDER
    ).first()
    
    if not elder:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Elder not found"
        )
    
    # Get relationships
    relationships = db.query(Relationship).filter(
        Relationship.elder_id == elder_id
    ).all()
    
    # Get prescriptions
    prescriptions = db.query(Prescription).filter(
        Prescription.elder_id == elder_id
    ).all()
    
    # Get alarms
    alarms = db.query(Alarm).filter(
        Alarm.elder_id == elder_id
    ).all()
    
    # Get alarm instances (last 30 days)
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    alarm_instances = db.query(AlarmInstance).join(Alarm).filter(
        Alarm.elder_id == elder_id,
        AlarmInstance.scheduled_at >= thirty_days_ago
    ).all()
    
    taken = len([ai for ai in alarm_instances if ai.status == InstanceStatus.ACKNOWLEDGED])
    total = len(alarm_instances)
    adherence = (taken / total * 100) if total > 0 else 0
    
    # Get alerts
    alerts = db.query(Alert).filter(
        Alert.elder_id == elder_id
    ).all()
    
    return {
        "elder": {
            "id": str(elder.id),
            "email": elder.email,
            "first_name": elder.first_name,
            "last_name": elder.last_name,
            "phone": elder.phone,
            "status": elder.status.value,
            "created_at": elder.created_at.isoformat() if elder.created_at else None,
            "last_login_at": elder.last_login_at.isoformat() if elder.last_login_at else None
        },
        "relationships": {
            "total": len(relationships),
            "caregivers": [
                {
                    "id": str(rel.id),
                    "caregiver_id": str(rel.caregiver_id),
                    "caregiver_role": rel.caregiver_role,
                    "status": rel.status
                }
                for rel in relationships
            ]
        },
        "prescriptions": {
            "total": len(prescriptions),
            "active": len([p for p in prescriptions if p.status == PrescriptionStatus.ACTIVE])
        },
        "alarms": {
            "total": len(alarms),
            "active": len([a for a in alarms if a.status == AlarmStatus.ACTIVE])
        },
        "adherence_30d": {
            "total_doses": total,
            "taken_doses": taken,
            "adherence_rate": round(adherence, 2)
        },
        "alerts": {
            "total": len(alerts),
            "unacknowledged": len([a for a in alerts if a.acknowledged_at is None])
        }
    }


@router.get("/system/activity")
def get_system_activity(
    hours: int = 24,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
) -> Dict[str, Any]:
    """Get recent system activity"""
    
    cutoff_time = datetime.utcnow() - timedelta(hours=hours)
    
    # Recent logins
    recent_logins = db.query(User).filter(
        User.last_login_at >= cutoff_time
    ).order_by(User.last_login_at.desc()).limit(10).all()
    
    # Recent alarm acknowledgments
    recent_acknowledgments = db.query(AlarmInstance).filter(
        AlarmInstance.acknowledged_at >= cutoff_time
    ).order_by(AlarmInstance.acknowledged_at.desc()).limit(10).all()
    
    # Recent alerts
    recent_alerts = db.query(Alert).filter(
        Alert.created_at >= cutoff_time
    ).order_by(Alert.created_at.desc()).limit(10).all()
    
    # Recent prescriptions
    recent_prescriptions = db.query(Prescription).filter(
        Prescription.created_at >= cutoff_time
    ).order_by(Prescription.created_at.desc()).limit(10).all()
    
    return {
        "period_hours": hours,
        "recent_logins": [
            {
                "user_id": str(u.id),
                "email": u.email,
                "role": u.role.value,
                "last_login_at": u.last_login_at.isoformat()
            }
            for u in recent_logins
        ],
        "recent_acknowledgments": [
            {
                "id": str(ai.id),
                "alarm_id": str(ai.alarm_id),
                "status": ai.status.value,
                "acknowledged_at": ai.acknowledged_at.isoformat()
            }
            for ai in recent_acknowledgments
        ],
        "recent_alerts": [
            {
                "id": str(a.id),
                "title": a.title,
                "priority": a.priority.value,
                "created_at": a.created_at.isoformat()
            }
            for a in recent_alerts
        ],
        "recent_prescriptions": [
            {
                "id": str(p.id),
                "elder_id": str(p.elder_id),
                "medication_id": str(p.medication_id),
                "created_at": p.created_at.isoformat()
            }
            for p in recent_prescriptions
        ]
    }

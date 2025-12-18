"""
Manual Confirmations API - Allow tutors to manually confirm medication intake
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID
from datetime import datetime

from app.database import get_db
from app.models import ManualConfirmation, AlarmInstance, User, UserRole, InstanceStatus
from app.auth import get_current_user
from pydantic import BaseModel, Field


# Schemas
class ManualConfirmationCreate(BaseModel):
    alarm_instance_id: UUID
    elder_id: UUID
    reason: str = Field(..., min_length=5, max_length=500)
    notes: str | None = Field(None, max_length=1000)


class ManualConfirmationResponse(BaseModel):
    id: UUID
    alarm_instance_id: UUID
    elder_id: UUID
    confirmed_by: UUID
    confirmed_at: datetime
    reason: str
    notes: str | None
    created_at: datetime

    class Config:
        from_attributes = True


router = APIRouter(prefix="/manual-confirmations", tags=["manual-confirmations"])


@router.post("/", response_model=ManualConfirmationResponse, status_code=status.HTTP_201_CREATED)
async def create_manual_confirmation(
    confirmation: ManualConfirmationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Manually confirm medication intake (Tutor only)
    
    This allows tutors to confirm that a patient has taken their medication
    even if the patient didn't acknowledge it in the app.
    """
    # Only tutors can manually confirm
    if current_user.role != UserRole.TUTOR:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only tutors can manually confirm medication intake"
        )
    
    # Verify alarm instance exists
    alarm_instance = db.query(AlarmInstance).filter(
        AlarmInstance.id == confirmation.alarm_instance_id
    ).first()
    
    if not alarm_instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alarm instance not found"
        )
    
    # Verify alarm instance belongs to the specified elder
    if str(alarm_instance.elder_id) != str(confirmation.elder_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Alarm instance does not belong to specified elder"
        )
    
    # Check if tutor has relationship with elder
    from app.models import Relationship, RelationshipStatus, CaregiverRole
    relationship = db.query(Relationship).filter(
        Relationship.elder_id == confirmation.elder_id,
        Relationship.caregiver_id == current_user.id,
        Relationship.status == RelationshipStatus.ACTIVE,
        Relationship.caregiver_role == CaregiverRole.TUTOR
    ).first()
    
    if not relationship:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have an active tutor relationship with this elder"
        )
    
    # Create manual confirmation
    db_confirmation = ManualConfirmation(
        alarm_instance_id=confirmation.alarm_instance_id,
        elder_id=confirmation.elder_id,
        confirmed_by=current_user.id,
        reason=confirmation.reason,
        notes=confirmation.notes
    )
    
    # Update alarm instance status
    alarm_instance.status = InstanceStatus.ACKNOWLEDGED
    alarm_instance.acknowledged_at = datetime.utcnow()
    alarm_instance.notes = f"Manually confirmed by tutor: {confirmation.reason}"
    
    db.add(db_confirmation)
    db.commit()
    db.refresh(db_confirmation)
    
    # TODO: Send notification to elder about manual confirmation
    # from app.services.notification_service import get_notification_service
    # notification_service = get_notification_service(db)
    # await notification_service.send_notification(
    #     user_id=str(confirmation.elder_id),
    #     title="Medication Confirmed",
    #     body=f"Your tutor confirmed your medication intake"
    # )
    
    return db_confirmation


@router.get("/", response_model=List[ManualConfirmationResponse])
def list_manual_confirmations(
    elder_id: UUID | None = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List manual confirmations
    
    - Tutors can see confirmations they made
    - Elders can see confirmations for their own medications
    - Doctors can see confirmations for their patients
    """
    query = db.query(ManualConfirmation)
    
    if current_user.role == UserRole.TUTOR:
        # Tutors see only their confirmations
        query = query.filter(ManualConfirmation.confirmed_by == current_user.id)
        
        if elder_id:
            # Verify tutor has relationship with this elder
            from app.models import Relationship, RelationshipStatus
            relationship = db.query(Relationship).filter(
                Relationship.elder_id == elder_id,
                Relationship.caregiver_id == current_user.id,
                Relationship.status == RelationshipStatus.ACTIVE
            ).first()
            
            if not relationship:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You do not have access to this elder's data"
                )
            query = query.filter(ManualConfirmation.elder_id == elder_id)
    
    elif current_user.role == UserRole.ELDER:
        # Elders see only their own confirmations
        query = query.filter(ManualConfirmation.elder_id == current_user.id)
    
    elif current_user.role == UserRole.DOCTOR:
        # Doctors see confirmations for their patients
        if elder_id:
            # Verify doctor has relationship with this elder
            from app.models import Relationship, RelationshipStatus
            relationship = db.query(Relationship).filter(
                Relationship.elder_id == elder_id,
                Relationship.caregiver_id == current_user.id,
                Relationship.status == RelationshipStatus.ACTIVE
            ).first()
            
            if not relationship:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You do not have access to this elder's data"
                )
            query = query.filter(ManualConfirmation.elder_id == elder_id)
        else:
            # Get all elders doctor has relationship with
            from app.models import Relationship, RelationshipStatus
            relationships = db.query(Relationship).filter(
                Relationship.caregiver_id == current_user.id,
                Relationship.status == RelationshipStatus.ACTIVE
            ).all()
            elder_ids = [r.elder_id for r in relationships]
            query = query.filter(ManualConfirmation.elder_id.in_(elder_ids))
    
    confirmations = query.order_by(ManualConfirmation.created_at.desc()).offset(skip).limit(limit).all()
    return confirmations


@router.get("/{confirmation_id}", response_model=ManualConfirmationResponse)
def get_manual_confirmation(
    confirmation_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get manual confirmation by ID"""
    confirmation = db.query(ManualConfirmation).filter(
        ManualConfirmation.id == confirmation_id
    ).first()
    
    if not confirmation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Manual confirmation not found"
        )
    
    # Permission check
    if current_user.role == UserRole.TUTOR:
        if confirmation.confirmed_by != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    elif current_user.role == UserRole.ELDER:
        if confirmation.elder_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    elif current_user.role == UserRole.DOCTOR:
        # Verify doctor has relationship with elder
        from app.models import Relationship, RelationshipStatus
        relationship = db.query(Relationship).filter(
            Relationship.elder_id == confirmation.elder_id,
            Relationship.caregiver_id == current_user.id,
            Relationship.status == RelationshipStatus.ACTIVE
        ).first()
        if not relationship:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    
    return confirmation

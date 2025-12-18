from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID
from datetime import datetime
import logging
from app.database import get_db
from app.models import User, Prescription, Relationship, RelationshipStatus, UserRole, PrescriptionStatus
from app.schemas import PrescriptionCreate, PrescriptionUpdate, PrescriptionResponse
from app.auth import get_current_user, get_current_doctor
from app.services.fcm_service import notify_prescription_created, notify_prescription_updated, notify_prescription_deleted

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/prescriptions", tags=["Prescriptions"])


def verify_doctor_elder_relationship(doctor_id: UUID, elder_id: UUID, db: Session) -> bool:
    """Verify active relationship between doctor and elder"""
    relationship = db.query(Relationship).filter(
        Relationship.caregiver_id == doctor_id,
        Relationship.elder_id == elder_id,
        Relationship.status == RelationshipStatus.ACTIVE
    ).first()
    return relationship is not None


@router.post("/", response_model=PrescriptionResponse, status_code=status.HTTP_201_CREATED)
def create_prescription(
    prescription_data: PrescriptionCreate,
    current_user: User = Depends(get_current_doctor),
    db: Session = Depends(get_db)
):
    """Create a new prescription (Doctor only)"""
    
    # Verify elder exists
    elder = db.query(User).filter(User.id == prescription_data.elder_id).first()
    if not elder or elder.role != UserRole.ELDER:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Elder not found"
        )
    
    # Verify relationship
    if not verify_doctor_elder_relationship(current_user.id, prescription_data.elder_id, db):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No active relationship with this elder"
        )
    
    # Create prescription
    prescription = Prescription(
        doctor_id=current_user.id,
        elder_id=prescription_data.elder_id,
        medicine_name=prescription_data.medicine_name,
        dosage=prescription_data.dosage,
        instructions=prescription_data.instructions,
        start_date=prescription_data.start_date,
        end_date=prescription_data.end_date,
        frequency_type=prescription_data.frequency_type,
        frequency_config=prescription_data.frequency_config,
        voice_message_url=prescription_data.voice_message_url,
        voice_duration_seconds=prescription_data.voice_duration_seconds,
        voice_uploaded_at=datetime.utcnow() if prescription_data.voice_message_url else None,
        metadata=prescription_data.metadata,
        status=PrescriptionStatus.ACTIVE
    )
    
    db.add(prescription)
    db.commit()
    db.refresh(prescription)
    
    # Send push notification to elder
    try:
        notify_prescription_created(
            elder_id=str(prescription.elder_id),
            prescription_id=str(prescription.id),
            medicine_name=prescription.medicine_name,
            db=db
        )
        logger.info(f"✅ Push notification sent for new prescription {prescription.id}")
    except Exception as e:
        logger.error(f"❌ Failed to send push notification: {e}")
        # Don't fail the request if notification fails
    
    return prescription


@router.get("/", response_model=List[PrescriptionResponse])
def list_prescriptions(
    elder_id: UUID = None,
    status: PrescriptionStatus = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List prescriptions (filtered by role)"""
    
    query = db.query(Prescription)
    
    if current_user.role == UserRole.DOCTOR:
        # Doctors see only their own prescriptions
        query = query.filter(Prescription.doctor_id == current_user.id)
    elif current_user.role == UserRole.ELDER:
        # Elders see only their prescriptions
        query = query.filter(Prescription.elder_id == current_user.id)
    elif current_user.role == UserRole.TUTOR:
        # Tutors see prescriptions for elders they care for
        elder_ids = db.query(Relationship.elder_id).filter(
            Relationship.caregiver_id == current_user.id,
            Relationship.status == RelationshipStatus.ACTIVE
        ).all()
        elder_ids = [e[0] for e in elder_ids]
        query = query.filter(Prescription.elder_id.in_(elder_ids))
    
    if elder_id:
        query = query.filter(Prescription.elder_id == elder_id)
    
    if status:
        query = query.filter(Prescription.status == status)
    
    prescriptions = query.all()
    return prescriptions


@router.get("/{prescription_id}", response_model=PrescriptionResponse)
def get_prescription(
    prescription_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get prescription by ID"""
    
    prescription = db.query(Prescription).filter(Prescription.id == prescription_id).first()
    if not prescription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prescription not found"
        )
    
    # Authorization check
    if current_user.role == UserRole.DOCTOR and prescription.doctor_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this prescription"
        )
    elif current_user.role == UserRole.ELDER and prescription.elder_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this prescription"
        )
    elif current_user.role == UserRole.TUTOR:
        # Check if tutor has relationship with elder
        relationship = db.query(Relationship).filter(
            Relationship.caregiver_id == current_user.id,
            Relationship.elder_id == prescription.elder_id,
            Relationship.status == RelationshipStatus.ACTIVE
        ).first()
        if not relationship:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to view this prescription"
            )
    
    return prescription


@router.patch("/{prescription_id}", response_model=PrescriptionResponse)
def update_prescription(
    prescription_id: UUID,
    prescription_update: PrescriptionUpdate,
    current_user: User = Depends(get_current_doctor),
    db: Session = Depends(get_db)
):
    """Update prescription (Doctor only, own prescriptions)"""
    
    prescription = db.query(Prescription).filter(Prescription.id == prescription_id).first()
    if not prescription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prescription not found"
        )
    
    # Only the prescribing doctor can update
    if prescription.doctor_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this prescription"
        )
    
    # Update fields
    update_data = prescription_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(prescription, field, value)
    
    if prescription_update.voice_message_url and not prescription.voice_uploaded_at:
        prescription.voice_uploaded_at = datetime.utcnow()
    
    db.commit()
    db.refresh(prescription)
    
    # Send push notification to elder
    try:
        notify_prescription_updated(
            elder_id=str(prescription.elder_id),
            prescription_id=str(prescription.id),
            medicine_name=prescription.medicine_name,
            db=db
        )
        logger.info(f"✅ Push notification sent for updated prescription {prescription.id}")
    except Exception as e:
        logger.error(f"❌ Failed to send push notification: {e}")
    
    return prescription


@router.delete("/{prescription_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_prescription(
    prescription_id: UUID,
    current_user: User = Depends(get_current_doctor),
    db: Session = Depends(get_db)
):
    """Delete prescription (Doctor only, own prescriptions)"""
    
    prescription = db.query(Prescription).filter(Prescription.id == prescription_id).first()
    if not prescription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prescription not found"
        )
    
    if prescription.doctor_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this prescription"
        )
    
    # Save info for notification before deleting
    elder_id = str(prescription.elder_id)
    prescription_id = str(prescription.id)
    medicine_name = prescription.medicine_name
    
    db.delete(prescription)
    db.commit()
    
    # Send push notification to elder
    try:
        notify_prescription_deleted(
            elder_id=elder_id,
            prescription_id=prescription_id,
            medicine_name=medicine_name,
            db=db
        )
        logger.info(f"✅ Push notification sent for deleted prescription {prescription_id}")
    except Exception as e:
        logger.error(f"❌ Failed to send push notification: {e}")
    
    return None

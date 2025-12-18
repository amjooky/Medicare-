"""
Medications API endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from typing import List, Optional
from uuid import UUID

from app.database import get_db
from app.models import Medication, MedicationForm, User, UserRole
from app.auth import get_current_user
from pydantic import BaseModel, Field


# Schemas
class MedicationBase(BaseModel):
    name_commercial: str = Field(..., max_length=255)
    name_generic: Optional[str] = Field(None, max_length=255)
    form: MedicationForm
    description: Optional[str] = None
    dosage_info: Optional[str] = None
    usage_instructions: Optional[str] = None
    side_effects: Optional[str] = None
    contraindications: Optional[str] = None
    image_url: Optional[str] = None
    category: Optional[str] = Field(None, max_length=100)
    requires_prescription: bool = True


class MedicationCreate(MedicationBase):
    pass


class MedicationUpdate(BaseModel):
    name_commercial: Optional[str] = Field(None, max_length=255)
    name_generic: Optional[str] = Field(None, max_length=255)
    form: Optional[MedicationForm] = None
    description: Optional[str] = None
    dosage_info: Optional[str] = None
    usage_instructions: Optional[str] = None
    side_effects: Optional[str] = None
    contraindications: Optional[str] = None
    image_url: Optional[str] = None
    category: Optional[str] = Field(None, max_length=100)
    requires_prescription: Optional[bool] = None
    active: Optional[bool] = None


class MedicationResponse(MedicationBase):
    id: UUID
    active: bool
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


router = APIRouter(prefix="/medications", tags=["medications"])


@router.post("/", response_model=MedicationResponse, status_code=status.HTTP_201_CREATED)
def create_medication(
    medication: MedicationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new medication (Admin only)"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can add medications"
        )
    
    db_medication = Medication(**medication.model_dump())
    db.add(db_medication)
    db.commit()
    db.refresh(db_medication)
    return db_medication


@router.get("/", response_model=List[MedicationResponse])
def list_medications(
    skip: int = 0,
    limit: int = 100,
    active_only: bool = True,
    form: Optional[MedicationForm] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all medications with optional filters"""
    query = db.query(Medication)
    
    if active_only:
        query = query.filter(Medication.active == True)
    
    if form:
        query = query.filter(Medication.form == form)
    
    if category:
        query = query.filter(Medication.category == category)
    
    medications = query.offset(skip).limit(limit).all()
    return medications


@router.get("/search", response_model=List[MedicationResponse])
def search_medications(
    q: str = Query(..., min_length=2, description="Search query"),
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Search medications by name (commercial or generic)"""
    search_pattern = f"%{q}%"
    
    medications = db.query(Medication).filter(
        and_(
            Medication.active == True,
            or_(
                Medication.name_commercial.ilike(search_pattern),
                Medication.name_generic.ilike(search_pattern)
            )
        )
    ).limit(limit).all()
    
    return medications


@router.get("/{medication_id}", response_model=MedicationResponse)
def get_medication(
    medication_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get medication by ID"""
    medication = db.query(Medication).filter(Medication.id == medication_id).first()
    if not medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medication not found"
        )
    return medication


@router.patch("/{medication_id}", response_model=MedicationResponse)
def update_medication(
    medication_id: UUID,
    medication_update: MedicationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update medication (Admin only)"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can update medications"
        )
    
    db_medication = db.query(Medication).filter(Medication.id == medication_id).first()
    if not db_medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medication not found"
        )
    
    update_data = medication_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_medication, field, value)
    
    db.commit()
    db.refresh(db_medication)
    return db_medication


@router.delete("/{medication_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_medication(
    medication_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Soft delete medication (Admin only)"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can delete medications"
        )
    
    db_medication = db.query(Medication).filter(Medication.id == medication_id).first()
    if not db_medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medication not found"
        )
    
    db_medication.active = False
    db.commit()
    return None

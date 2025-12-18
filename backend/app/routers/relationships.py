from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID
from datetime import datetime
import secrets
import string
from app.database import get_db
from app.models import User, Relationship, RelationshipStatus, CaregiverRole, UserRole
from app.schemas import (
    RelationshipCreate, RelationshipResponse, RelationshipAccept,
    RelationshipRevoke, RelationshipWithUsers
)
from app.auth import get_current_user

router = APIRouter(prefix="/relationships", tags=["Relationships"])


def generate_invite_code(length: int = 8) -> str:
    """Generate random invite code"""
    characters = string.ascii_uppercase + string.digits
    return ''.join(secrets.choice(characters) for _ in range(length))


@router.post("/", response_model=RelationshipResponse, status_code=status.HTTP_201_CREATED)
def create_relationship(
    relationship_data: RelationshipCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new relationship (Doctor/Tutor invites Elder, or vice versa)"""
    
    # Verify elder exists
    elder = db.query(User).filter(User.id == relationship_data.elder_id).first()
    if not elder or elder.role != UserRole.ELDER:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Elder not found"
        )
    
    # Check if relationship already exists
    existing = db.query(Relationship).filter(
        Relationship.elder_id == relationship_data.elder_id,
        Relationship.caregiver_id == current_user.id,
        Relationship.status.in_([RelationshipStatus.PENDING, RelationshipStatus.ACTIVE])
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Relationship already exists"
        )
    
    # Create relationship
    relationship = Relationship(
        elder_id=relationship_data.elder_id,
        caregiver_id=current_user.id,
        caregiver_role=relationship_data.caregiver_role,
        invite_code=generate_invite_code(),
        invited_by=current_user.id,
        notes=relationship_data.notes,
        status=RelationshipStatus.PENDING
    )
    
    db.add(relationship)
    db.commit()
    db.refresh(relationship)
    
    return relationship


@router.post("/accept", response_model=RelationshipResponse)
def accept_relationship(
    accept_data: RelationshipAccept,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Accept a pending relationship using invite code"""
    
    relationship = db.query(Relationship).filter(
        Relationship.invite_code == accept_data.invite_code,
        Relationship.status == RelationshipStatus.PENDING
    ).first()
    
    if not relationship:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid or expired invite code"
        )
    
    # Check if current user is the elder
    if relationship.elder_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the elder can accept this invitation"
        )
    
    relationship.status = RelationshipStatus.ACTIVE
    relationship.accepted_at = datetime.utcnow()
    
    db.commit()
    db.refresh(relationship)
    
    return relationship


@router.get("/", response_model=List[RelationshipResponse])
def list_my_relationships(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all relationships for current user"""
    
    if current_user.role == UserRole.ELDER:
        relationships = db.query(Relationship).filter(
            Relationship.elder_id == current_user.id,
            Relationship.status == RelationshipStatus.ACTIVE
        ).all()
    else:
        relationships = db.query(Relationship).filter(
            Relationship.caregiver_id == current_user.id,
            Relationship.status == RelationshipStatus.ACTIVE
        ).all()
    
    return relationships


@router.get("/my-caregivers")
def get_my_caregivers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get list of caregivers (for elders) with enriched data"""
    
    if current_user.role != UserRole.ELDER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This endpoint is only for elders"
        )
    
    # Get active relationships where user is the elder
    relationships = db.query(Relationship).filter(
        Relationship.elder_id == current_user.id,
        Relationship.status == RelationshipStatus.ACTIVE
    ).all()
    
    caregivers = []
    for rel in relationships:
        caregiver = db.query(User).filter(User.id == rel.caregiver_id).first()
        if caregiver:
            caregivers.append({
                "id": str(caregiver.id),
                "email": caregiver.email,
                "first_name": caregiver.first_name,
                "last_name": caregiver.last_name,
                "full_name": f"{caregiver.first_name} {caregiver.last_name}",
                "phone": caregiver.phone,
                "avatar_url": caregiver.avatar_url,
                "role": rel.caregiver_role.value,
                "relationship_since": rel.accepted_at.isoformat() if rel.accepted_at else rel.created_at.isoformat(),
                "relationship_id": str(rel.id)
            })
    
    return caregivers


@router.get("/{relationship_id}", response_model=RelationshipResponse)
def get_relationship(
    relationship_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get relationship by ID"""
    
    relationship = db.query(Relationship).filter(Relationship.id == relationship_id).first()
    if not relationship:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Relationship not found"
        )
    
    # Check authorization
    if relationship.elder_id != current_user.id and relationship.caregiver_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this relationship"
        )
    
    return relationship


@router.post("/{relationship_id}/revoke", response_model=RelationshipResponse)
def revoke_relationship(
    relationship_id: UUID,
    revoke_data: RelationshipRevoke,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Revoke an active relationship"""
    
    relationship = db.query(Relationship).filter(Relationship.id == relationship_id).first()
    if not relationship:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Relationship not found"
        )
    
    # Check authorization
    if relationship.elder_id != current_user.id and relationship.caregiver_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to revoke this relationship"
        )
    
    if relationship.status != RelationshipStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Relationship is not active"
        )
    
    relationship.status = RelationshipStatus.REVOKED
    relationship.revoked_at = datetime.utcnow()
    relationship.revoked_by = current_user.id
    relationship.revoke_reason = revoke_data.reason
    
    db.commit()
    db.refresh(relationship)
    
    return relationship

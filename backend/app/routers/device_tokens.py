"""
Device Tokens API endpoints for push notifications
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
from datetime import datetime

from app.database import get_db
from app.models import DeviceToken, User
from app.auth import get_current_user
from pydantic import BaseModel, Field


# Schemas
class DeviceTokenCreate(BaseModel):
    token: str = Field(..., max_length=255)
    platform: str = Field(..., max_length=20, pattern="^(ios|android|web)$")
    device_name: Optional[str] = Field(None, max_length=255)
    device_model: Optional[str] = Field(None, max_length=100)
    os_version: Optional[str] = Field(None, max_length=50)
    app_version: Optional[str] = Field(None, max_length=50)


class DeviceTokenResponse(BaseModel):
    id: UUID
    token: str
    platform: str
    device_name: Optional[str]
    device_model: Optional[str]
    os_version: Optional[str]
    app_version: Optional[str]
    active: bool
    last_used_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


router = APIRouter(prefix="/device-tokens", tags=["device-tokens"])


@router.post("/", response_model=DeviceTokenResponse, status_code=status.HTTP_201_CREATED)
def register_device_token(
    device_token: DeviceTokenCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Register a new device token for push notifications"""
    # Check if token already exists
    existing_token = db.query(DeviceToken).filter(
        DeviceToken.token == device_token.token
    ).first()
    
    if existing_token:
        # Update existing token
        existing_token.active = True
        existing_token.user_id = current_user.id
        existing_token.device_name = device_token.device_name
        existing_token.device_model = device_token.device_model
        existing_token.os_version = device_token.os_version
        existing_token.app_version = device_token.app_version
        existing_token.last_used_at = datetime.utcnow()
        db.commit()
        db.refresh(existing_token)
        return existing_token
    
    # Create new token
    db_token = DeviceToken(
        user_id=current_user.id,
        **device_token.model_dump()
    )
    db.add(db_token)
    db.commit()
    db.refresh(db_token)
    return db_token


@router.get("/", response_model=List[DeviceTokenResponse])
def list_device_tokens(
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all device tokens for current user"""
    query = db.query(DeviceToken).filter(DeviceToken.user_id == current_user.id)
    
    if active_only:
        query = query.filter(DeviceToken.active == True)
    
    tokens = query.all()
    return tokens


@router.delete("/{token_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_device_token(
    token_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Deactivate a device token"""
    db_token = db.query(DeviceToken).filter(
        DeviceToken.id == token_id,
        DeviceToken.user_id == current_user.id
    ).first()
    
    if not db_token:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device token not found"
        )
    
    db_token.active = False
    db.commit()
    return None


@router.post("/{token_id}/refresh", response_model=DeviceTokenResponse)
def refresh_device_token(
    token_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update last_used_at for a device token"""
    db_token = db.query(DeviceToken).filter(
        DeviceToken.id == token_id,
        DeviceToken.user_id == current_user.id
    ).first()
    
    if not db_token:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device token not found"
        )
    
    db_token.last_used_at = datetime.utcnow()
    db.commit()
    db.refresh(db_token)
    return db_token

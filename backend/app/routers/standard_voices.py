"""
Standard Voice Messages API - Pre-recorded voice message library
"""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
import os

from app.database import get_db
from app.models import StandardVoiceMessage, User, UserRole
from app.auth import get_current_user
from pydantic import BaseModel, Field


# Schemas
class StandardVoiceCreate(BaseModel):
    title: str = Field(..., max_length=255)
    description: Optional[str] = None
    language: str = Field(..., pattern="^(fr|ar|en)$")
    context: Optional[str] = Field(None, max_length=100)
    category: Optional[str] = Field(None, max_length=100)


class StandardVoiceResponse(BaseModel):
    id: UUID
    title: str
    description: Optional[str]
    language: str
    context: Optional[str]
    category: Optional[str]
    duration_seconds: int
    usage_count: int
    active: bool
    created_at: str

    class Config:
        from_attributes = True


router = APIRouter(prefix="/standard-voices", tags=["standard-voices"])


@router.get("/", response_model=List[StandardVoiceResponse])
def list_standard_voices(
    language: Optional[str] = None,
    context: Optional[str] = None,
    category: Optional[str] = None,
    active_only: bool = True,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Browse standard voice message library
    
    Available to all authenticated users
    """
    query = db.query(StandardVoiceMessage)
    
    if active_only:
        query = query.filter(StandardVoiceMessage.active == True)
    
    if language:
        query = query.filter(StandardVoiceMessage.language == language)
    
    if context:
        query = query.filter(StandardVoiceMessage.context == context)
    
    if category:
        query = query.filter(StandardVoiceMessage.category == category)
    
    voices = query.order_by(StandardVoiceMessage.usage_count.desc()).offset(skip).limit(limit).all()
    return voices


@router.get("/languages")
def get_available_languages(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get list of available languages"""
    languages = db.query(StandardVoiceMessage.language).filter(
        StandardVoiceMessage.active == True
    ).distinct().all()
    
    return {"languages": [lang[0] for lang in languages]}


@router.get("/contexts")
def get_available_contexts(
    language: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get list of available contexts"""
    query = db.query(StandardVoiceMessage.context).filter(
        StandardVoiceMessage.active == True,
        StandardVoiceMessage.context.isnot(None)
    )
    
    if language:
        query = query.filter(StandardVoiceMessage.language == language)
    
    contexts = query.distinct().all()
    
    return {"contexts": [ctx[0] for ctx in contexts if ctx[0]]}


@router.get("/{voice_id}", response_model=StandardVoiceResponse)
def get_standard_voice(
    voice_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get standard voice message details"""
    voice = db.query(StandardVoiceMessage).filter(
        StandardVoiceMessage.id == voice_id
    ).first()
    
    if not voice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Standard voice message not found"
        )
    
    return voice


@router.get("/{voice_id}/download")
def download_standard_voice(
    voice_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Download/stream standard voice message file
    
    Increments usage count
    """
    voice = db.query(StandardVoiceMessage).filter(
        StandardVoiceMessage.id == voice_id
    ).first()
    
    if not voice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Standard voice message not found"
        )
    
    if not voice.active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This voice message is no longer available"
        )
    
    # Increment usage count
    voice.usage_count += 1
    db.commit()
    
    # Check if file exists
    if not os.path.exists(voice.file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Voice file not found on server"
        )
    
    return FileResponse(
        voice.file_path,
        media_type="audio/mpeg",
        filename=f"{voice.title}.mp3"
    )


@router.post("/", response_model=StandardVoiceResponse, status_code=status.HTTP_201_CREATED)
async def create_standard_voice(
    title: str,
    language: str,
    file: UploadFile = File(...),
    description: Optional[str] = None,
    context: Optional[str] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Upload a new standard voice message (Admin only)
    
    This creates pre-recorded messages that doctors can use
    """
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can add standard voice messages"
        )
    
    # Validate language
    if language not in ["fr", "ar", "en"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Language must be 'fr', 'ar', or 'en'"
        )
    
    # Validate file type
    if not file.content_type or not file.content_type.startswith("audio/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be an audio file"
        )
    
    # Create directory for standard voices
    standard_voices_dir = "uploads/standard_voices"
    os.makedirs(standard_voices_dir, exist_ok=True)
    
    # Save file
    import uuid as uuid_module
    file_path = os.path.join(standard_voices_dir, f"{uuid_module.uuid4().hex}_{file.filename}")
    
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)
    
    file_size = os.path.getsize(file_path)
    
    # TODO: Get actual duration (for now, estimate based on file size)
    # For production, use a library like mutagen or ffmpeg
    duration_seconds = int(file_size / (128 * 1024 / 8))  # Rough estimate for 128kbps
    
    # Create database entry
    db_voice = StandardVoiceMessage(
        title=title,
        description=description,
        language=language,
        context=context,
        category=category,
        file_path=file_path,
        file_size_bytes=file_size,
        duration_seconds=duration_seconds
    )
    
    db.add(db_voice)
    db.commit()
    db.refresh(db_voice)
    
    return db_voice


@router.patch("/{voice_id}", response_model=StandardVoiceResponse)
def update_standard_voice(
    voice_id: UUID,
    update_data: StandardVoiceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update standard voice message metadata (Admin only)"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can update standard voice messages"
        )
    
    voice = db.query(StandardVoiceMessage).filter(
        StandardVoiceMessage.id == voice_id
    ).first()
    
    if not voice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Standard voice message not found"
        )
    
    # Update fields
    for field, value in update_data.model_dump(exclude_unset=True).items():
        setattr(voice, field, value)
    
    db.commit()
    db.refresh(voice)
    
    return voice


@router.delete("/{voice_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_standard_voice(
    voice_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Soft delete standard voice message (Admin only)"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can delete standard voice messages"
        )
    
    voice = db.query(StandardVoiceMessage).filter(
        StandardVoiceMessage.id == voice_id
    ).first()
    
    if not voice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Standard voice message not found"
        )
    
    # Soft delete
    voice.active = False
    db.commit()
    
    return None

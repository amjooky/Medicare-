from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID
from datetime import datetime
import os
import aiofiles
from pathlib import Path
from app.database import get_db
from app.models import User, VoiceMessage, VoiceMessageStatus
from app.schemas import VoiceMessageResponse
from app.auth import get_current_user
from app.config import get_settings

router = APIRouter(prefix="/voice-messages", tags=["Voice Messages"])
settings = get_settings()

# Ensure upload directory exists
os.makedirs(settings.upload_dir, exist_ok=True)


@router.post("/upload", response_model=VoiceMessageResponse, status_code=status.HTTP_201_CREATED)
async def upload_voice_message(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload a voice message file"""
    
    # Validate file type
    if file.content_type not in settings.allowed_audio_types_list:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not allowed. Allowed types: {settings.allowed_audio_types}"
        )
    
    # Read file
    content = await file.read()
    file_size = len(content)
    
    # Check file size
    if file_size > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Maximum size: {settings.max_upload_size_mb}MB"
        )
    
    # Generate unique filename
    file_extension = Path(file.filename).suffix
    unique_filename = f"{current_user.id}_{UUID.uuid4()}{file_extension}"
    file_path = os.path.join(settings.upload_dir, unique_filename)
    
    # Save file
    async with aiofiles.open(file_path, 'wb') as f:
        await f.write(content)
    
    # Estimate duration (rough estimate: 1MB = ~60 seconds for typical audio)
    # In production, you'd use a library like pydub or ffprobe to get actual duration
    estimated_duration = max(1, int(file_size / (1024 * 1024) * 60))
    
    # Create database record
    voice_message = VoiceMessage(
        uploader_id=current_user.id,
        file_name=file.filename,
        file_path=file_path,
        file_size_bytes=file_size,
        mime_type=file.content_type,
        duration_seconds=min(estimated_duration, settings.max_voice_duration_seconds),
        status=VoiceMessageStatus.ACTIVE
    )
    
    db.add(voice_message)
    db.commit()
    db.refresh(voice_message)
    
    return voice_message


@router.get("/", response_model=List[VoiceMessageResponse])
def list_voice_messages(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List voice messages uploaded by current user"""
    
    messages = db.query(VoiceMessage).filter(
        VoiceMessage.uploader_id == current_user.id,
        VoiceMessage.status == VoiceMessageStatus.ACTIVE
    ).offset(skip).limit(limit).all()
    
    return messages


@router.get("/{message_id}", response_model=VoiceMessageResponse)
def get_voice_message(
    message_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get voice message by ID"""
    
    message = db.query(VoiceMessage).filter(VoiceMessage.id == message_id).first()
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Voice message not found"
        )
    
    # Authorization (only uploader can access)
    if message.uploader_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this voice message"
        )
    
    return message


@router.get("/{message_id}/download")
def download_voice_message(
    message_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Download voice message file"""
    
    message = db.query(VoiceMessage).filter(VoiceMessage.id == message_id).first()
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Voice message not found"
        )
    
    # Check authorization
    if message.uploader_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to download this voice message"
        )
    
    # Check if file exists
    if not os.path.exists(message.file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found on server"
        )
    
    return FileResponse(
        path=message.file_path,
        media_type=message.mime_type,
        filename=message.file_name
    )


@router.delete("/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_voice_message(
    message_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete voice message (soft delete)"""
    
    message = db.query(VoiceMessage).filter(VoiceMessage.id == message_id).first()
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Voice message not found"
        )
    
    if message.uploader_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this voice message"
        )
    
    # Soft delete
    message.status = VoiceMessageStatus.DELETED
    message.deleted_at = datetime.utcnow()
    
    db.commit()
    return None

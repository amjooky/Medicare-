from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, Dict, Any, List
from datetime import datetime, date, time
from uuid import UUID
from app.models import (
    UserRole, UserStatus, RelationshipStatus, CaregiverRole,
    PrescriptionStatus, FrequencyType, AlarmStatus, CreatorRole,
    InstanceStatus, VoiceMessageStatus, AuditAction
)


# ============================================
# AUTH SCHEMAS
# ============================================

class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=100)
    role: UserRole
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    timezone: str = "UTC"


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: Optional[Dict[str, Any]] = None

    class Config:
        extra = "allow"  # Allow extra fields


class RefreshTokenRequest(BaseModel):
    refresh_token: str


# ============================================
# USER SCHEMAS
# ============================================

class UserBase(BaseModel):
    email: EmailStr
    role: UserRole
    first_name: str
    last_name: str
    phone: Optional[str] = None
    timezone: str = "UTC"
    avatar_url: Optional[str] = None


class UserCreate(UserBase):
    password: str = Field(..., min_length=8)


class UserUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    timezone: Optional[str] = None
    avatar_url: Optional[str] = None
    settings: Optional[Dict[str, Any]] = None


class UserResponse(UserBase):
    id: UUID
    status: UserStatus
    email_verified: bool
    last_login_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    settings: Dict[str, Any]

    class Config:
        from_attributes = True


# ============================================
# RELATIONSHIP SCHEMAS
# ============================================

class RelationshipCreate(BaseModel):
    elder_id: UUID
    caregiver_role: CaregiverRole
    notes: Optional[str] = None


class RelationshipAccept(BaseModel):
    invite_code: str


class RelationshipRevoke(BaseModel):
    reason: Optional[str] = None


class RelationshipResponse(BaseModel):
    id: UUID
    elder_id: UUID
    caregiver_id: UUID
    caregiver_role: CaregiverRole
    status: RelationshipStatus
    invite_code: Optional[str]
    invited_at: datetime
    accepted_at: Optional[datetime]
    revoked_at: Optional[datetime]
    revoke_reason: Optional[str]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class RelationshipWithUsers(RelationshipResponse):
    elder: UserResponse
    caregiver: UserResponse

    class Config:
        from_attributes = True


# ============================================
# PRESCRIPTION SCHEMAS
# ============================================

class PrescriptionCreate(BaseModel):
    elder_id: UUID
    medicine_name: str = Field(..., min_length=1, max_length=255)
    dosage: str = Field(..., min_length=1, max_length=100)
    instructions: Optional[str] = None
    start_date: date
    end_date: Optional[date] = None
    frequency_type: FrequencyType
    frequency_config: Dict[str, Any]
    voice_message_url: Optional[str] = None
    voice_duration_seconds: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = {}

    @validator('end_date')
    def end_date_after_start(cls, v, values):
        if v and 'start_date' in values and v < values['start_date']:
            raise ValueError('end_date must be after start_date')
        return v


class PrescriptionUpdate(BaseModel):
    medicine_name: Optional[str] = Field(None, min_length=1, max_length=255)
    dosage: Optional[str] = Field(None, min_length=1, max_length=100)
    instructions: Optional[str] = None
    end_date: Optional[date] = None
    frequency_type: Optional[FrequencyType] = None
    frequency_config: Optional[Dict[str, Any]] = None
    voice_message_url: Optional[str] = None
    voice_duration_seconds: Optional[int] = None
    status: Optional[PrescriptionStatus] = None
    metadata: Optional[Dict[str, Any]] = None


class PrescriptionResponse(BaseModel):
    id: UUID
    doctor_id: UUID
    elder_id: UUID
    medicine_name: str
    dosage: str
    instructions: Optional[str]
    start_date: date
    end_date: Optional[date]
    frequency_type: FrequencyType
    frequency_config: Dict[str, Any]
    voice_message_url: Optional[str]
    voice_duration_seconds: Optional[int]
    voice_uploaded_at: Optional[datetime]
    status: PrescriptionStatus
    metadata: Dict[str, Any]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============================================
# ALARM SCHEMAS
# ============================================

class AlarmCreate(BaseModel):
    elder_id: UUID
    prescription_id: Optional[UUID] = None
    label: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    time: time
    recurrence_rule: Dict[str, Any]
    voice_message_url: Optional[str] = None
    voice_duration_seconds: Optional[int] = None
    acknowledgment_window_minutes: int = 30
    require_location: bool = False
    metadata: Optional[Dict[str, Any]] = {}


class AlarmUpdate(BaseModel):
    label: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    time: Optional[time] = None
    recurrence_rule: Optional[Dict[str, Any]] = None
    voice_message_url: Optional[str] = None
    voice_duration_seconds: Optional[int] = None
    acknowledgment_window_minutes: Optional[int] = None
    require_location: Optional[bool] = None
    status: Optional[AlarmStatus] = None
    metadata: Optional[Dict[str, Any]] = None


class AlarmResponse(BaseModel):
    id: UUID
    elder_id: UUID
    creator_id: Optional[UUID]
    creator_role: CreatorRole
    prescription_id: Optional[UUID]
    label: str
    description: Optional[str]
    time: time
    recurrence_rule: Dict[str, Any]
    voice_message_url: Optional[str]
    voice_duration_seconds: Optional[int]
    acknowledgment_window_minutes: int
    require_location: bool
    status: AlarmStatus
    metadata: Dict[str, Any]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============================================
# ALARM INSTANCE SCHEMAS
# ============================================

class AlarmInstanceCreate(BaseModel):
    alarm_id: UUID
    scheduled_at: datetime
    scheduled_timezone: str = "UTC"
    metadata: Optional[Dict[str, Any]] = {}


class AlarmInstanceAcknowledge(BaseModel):
    acknowledgment_location: Optional[Dict[str, float]] = None
    notes: Optional[str] = None


class AlarmInstanceSkip(BaseModel):
    reason: Optional[str] = None


class AlarmInstanceResponse(BaseModel):
    id: UUID
    alarm_id: UUID
    elder_id: UUID
    scheduled_at: datetime
    scheduled_timezone: str
    triggered_at: Optional[datetime]
    acknowledged_at: Optional[datetime]
    missed_at: Optional[datetime]
    snoozed_until: Optional[datetime]
    skipped_at: Optional[datetime]
    skipped_by: Optional[UUID]
    status: InstanceStatus
    acknowledgment_delay_seconds: Optional[int]
    acknowledgment_location: Optional[Dict[str, Any]]
    notes: Optional[str]
    metadata: Dict[str, Any]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============================================
# VOICE MESSAGE SCHEMAS
# ============================================

class VoiceMessageResponse(BaseModel):
    id: UUID
    uploader_id: UUID
    file_name: str
    file_path: str
    file_size_bytes: int
    mime_type: str
    duration_seconds: int
    used_by_prescriptions: int
    used_by_alarms: int
    status: VoiceMessageStatus
    metadata: Dict[str, Any]
    uploaded_at: datetime

    class Config:
        from_attributes = True


# ============================================
# AUDIT LOG SCHEMAS
# ============================================

class AuditLogResponse(BaseModel):
    id: UUID
    user_id: Optional[UUID]
    action: AuditAction
    entity_type: str
    entity_id: UUID
    changes: Optional[Dict[str, Any]]
    ip_address: Optional[str]
    user_agent: Optional[str]
    timestamp: datetime

    class Config:
        from_attributes = True


# ============================================
# COMMON RESPONSE SCHEMAS
# ============================================

class MessageResponse(BaseModel):
    message: str
    detail: Optional[str] = None


class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int
    page_size: int
    total_pages: int


class ErrorResponse(BaseModel):
    detail: str
    error_code: Optional[str] = None

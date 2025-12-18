import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Boolean, Integer, BigInteger, Text, DateTime, Date, Time,
    ForeignKey, Enum as SQLEnum, TIMESTAMP, CheckConstraint, UniqueConstraint, Index
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.types import TypeDecorator, CHAR, JSON
import json
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.database import Base


# ============================================
# ENUMS
# ============================================

class UserRole(str, enum.Enum):
    DOCTOR = "doctor"
    ELDER = "elder"
    TUTOR = "tutor"
    ADMIN = "admin"


class UserStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"


class RelationshipStatus(str, enum.Enum):
    PENDING = "pending"
    ACTIVE = "active"
    REVOKED = "revoked"
    EXPIRED = "expired"


class CaregiverRole(str, enum.Enum):
    DOCTOR = "doctor"
    TUTOR = "tutor"


class PrescriptionStatus(str, enum.Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class FrequencyType(str, enum.Enum):
    ONCE = "once"
    DAILY = "daily"
    HOURLY = "hourly"
    WEEKLY = "weekly"
    CUSTOM = "custom"


class AlarmStatus(str, enum.Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    DELETED = "deleted"


class CreatorRole(str, enum.Enum):
    DOCTOR = "doctor"
    TUTOR = "tutor"
    ELDER = "elder"


class InstanceStatus(str, enum.Enum):
    SCHEDULED = "scheduled"
    TRIGGERED = "triggered"
    ACKNOWLEDGED = "acknowledged"
    MISSED = "missed"
    SNOOZED = "snoozed"
    SKIPPED = "skipped"


class VoiceMessageStatus(str, enum.Enum):
    UPLOADING = "uploading"
    ACTIVE = "active"
    DELETED = "deleted"


class AuditAction(str, enum.Enum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    VIEW = "view"
    INVITE = "invite"
    ACCEPT = "accept"
    REVOKE = "revoke"
    ACKNOWLEDGE = "acknowledge"
    SKIP = "skip"
    SNOOZE = "snooze"


class MedicationForm(str, enum.Enum):
    TABLET = "tablet"
    CAPSULE = "capsule"
    LIQUID = "liquid"
    INJECTION = "injection"
    CREAM = "cream"
    DROPS = "drops"
    INHALER = "inhaler"
    PATCH = "patch"
    SUPPOSITORY = "suppository"
    OTHER = "other"


class NotificationChannel(str, enum.Enum):
    PUSH = "push"
    SMS = "sms"
    EMAIL = "email"
    CALL = "call"


class NotificationStatus(str, enum.Enum):
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    READ = "read"


class AlertType(str, enum.Enum):
    MISSED_DOSE = "missed_dose"
    UPCOMING_DOSE = "upcoming_dose"
    TREATMENT_END = "treatment_end"
    LOW_ADHERENCE = "low_adherence"
    SIDE_EFFECT = "side_effect"
    CUSTOM = "custom"


class AlertPriority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


# ============================================
# MODELS
# ============================================

class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(SQLEnum(UserRole), nullable=False, index=True)
    status = Column(SQLEnum(UserStatus), default=UserStatus.ACTIVE, index=True)

    # Profile
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    phone = Column(String(20))
    timezone = Column(String(50), default="UTC")
    avatar_url = Column(Text)

    # Settings (extensible JSON)
    settings = Column(JSON, default={})

    # Metadata
    last_login_at = Column(DateTime(timezone=True))
    email_verified = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    relationships_as_elder = relationship("Relationship", foreign_keys="[Relationship.elder_id]", back_populates="elder")
    relationships_as_caregiver = relationship("Relationship", foreign_keys="[Relationship.caregiver_id]", back_populates="caregiver")
    prescriptions_as_doctor = relationship("Prescription", foreign_keys="[Prescription.doctor_id]", back_populates="doctor")
    prescriptions_as_elder = relationship("Prescription", foreign_keys="[Prescription.elder_id]", back_populates="elder")
    alarms_as_elder = relationship("Alarm", foreign_keys="[Alarm.elder_id]", back_populates="elder")
    alarms_as_creator = relationship("Alarm", foreign_keys="[Alarm.creator_id]", back_populates="creator")
    alarm_instances = relationship("AlarmInstance", foreign_keys="[AlarmInstance.elder_id]", back_populates="elder")
    voice_messages = relationship("VoiceMessage", back_populates="uploader")
    refresh_tokens = relationship("RefreshToken", back_populates="user")

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"


class Relationship(Base):
    __tablename__ = "relationships"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    elder_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    caregiver_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    caregiver_role = Column(SQLEnum(CaregiverRole), nullable=False)
    status = Column(SQLEnum(RelationshipStatus), default=RelationshipStatus.PENDING, index=True)

    # Invitation flow
    invite_code = Column(String(10), unique=True, index=True)
    invited_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    invited_at = Column(DateTime(timezone=True), default=func.now())
    accepted_at = Column(DateTime(timezone=True))
    revoked_at = Column(DateTime(timezone=True))
    revoked_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    revoke_reason = Column(Text)

    # Metadata
    notes = Column(Text)
    extra_data = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    elder = relationship("User", foreign_keys=[elder_id], back_populates="relationships_as_elder")
    caregiver = relationship("User", foreign_keys=[caregiver_id], back_populates="relationships_as_caregiver")

    __table_args__ = (
        UniqueConstraint('elder_id', 'caregiver_id', 'status', name='unique_active_relationship'),
    )

    def __repr__(self):
        return f"<Relationship {self.elder_id} ↔ {self.caregiver_id} ({self.status})>"


class Prescription(Base):
    __tablename__ = "prescriptions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    doctor_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    elder_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # Medicine details
    medicine_name = Column(String(255), nullable=False)
    dosage = Column(String(100), nullable=False)
    instructions = Column(Text)

    # Scheduling
    start_date = Column(Date, nullable=False, index=True)
    end_date = Column(Date, index=True)
    frequency_type = Column(SQLEnum(FrequencyType), nullable=False)
    frequency_config = Column(JSON, nullable=False)

    # Voice message
    voice_message_url = Column(Text)
    voice_duration_seconds = Column(Integer)
    voice_uploaded_at = Column(DateTime(timezone=True))

    # Status
    status = Column(SQLEnum(PrescriptionStatus), default=PrescriptionStatus.ACTIVE, index=True)

    # Metadata
    extra_data = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    doctor = relationship("User", foreign_keys=[doctor_id], back_populates="prescriptions_as_doctor")
    elder = relationship("User", foreign_keys=[elder_id], back_populates="prescriptions_as_elder")
    alarms = relationship("Alarm", back_populates="prescription")

    __table_args__ = (
        CheckConstraint('end_date IS NULL OR end_date >= start_date', name='check_date_range'),
    )

    def __repr__(self):
        return f"<Prescription {self.medicine_name} for {self.elder_id}>"


class Alarm(Base):
    __tablename__ = "alarms"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    elder_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    creator_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), index=True)
    creator_role = Column(SQLEnum(CreatorRole), nullable=False)

    # Optional link to prescription
    prescription_id = Column(UUID(as_uuid=True), ForeignKey("prescriptions.id", ondelete="SET NULL"), index=True)

    # Alarm details
    label = Column(String(255), nullable=False)
    description = Column(Text)

    # Scheduling
    time = Column(Time, nullable=False, index=True)
    recurrence_rule = Column(JSON, nullable=False)

    # Voice message
    voice_message_url = Column(Text)
    voice_duration_seconds = Column(Integer)

    # Acknowledgment settings
    acknowledgment_window_minutes = Column(Integer, default=30)
    require_location = Column(Boolean, default=False)

    # Status
    status = Column(SQLEnum(AlarmStatus), default=AlarmStatus.ACTIVE, index=True)

    # Metadata
    extra_data = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    elder = relationship("User", foreign_keys=[elder_id], back_populates="alarms_as_elder")
    creator = relationship("User", foreign_keys=[creator_id], back_populates="alarms_as_creator")
    prescription = relationship("Prescription", back_populates="alarms")
    instances = relationship("AlarmInstance", back_populates="alarm")

    def __repr__(self):
        return f"<Alarm {self.label} at {self.time}>"


class AlarmInstance(Base):
    __tablename__ = "alarm_instances"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    alarm_id = Column(UUID(as_uuid=True), ForeignKey("alarms.id", ondelete="CASCADE"), nullable=False, index=True)
    elder_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # Scheduling
    scheduled_at = Column(DateTime(timezone=True), nullable=False, index=True)
    scheduled_timezone = Column(String(50), nullable=False)

    # Execution
    triggered_at = Column(DateTime(timezone=True))
    acknowledged_at = Column(DateTime(timezone=True))
    missed_at = Column(DateTime(timezone=True))
    snoozed_until = Column(DateTime(timezone=True))
    skipped_at = Column(DateTime(timezone=True))
    skipped_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))

    # Status
    status = Column(SQLEnum(InstanceStatus), default=InstanceStatus.SCHEDULED, index=True)

    # Acknowledgment details
    acknowledgment_delay_seconds = Column(Integer)
    acknowledgment_location = Column(JSON)
    notes = Column(Text)

    # Metadata
    extra_data = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    alarm = relationship("Alarm", back_populates="instances")
    elder = relationship("User", foreign_keys=[elder_id], back_populates="alarm_instances")

    __table_args__ = (
        Index('idx_instances_composite', 'elder_id', 'scheduled_at', 'status'),
    )

    def __repr__(self):
        return f"<AlarmInstance {self.alarm_id} at {self.scheduled_at} ({self.status})>"


class VoiceMessage(Base):
    __tablename__ = "voice_messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    uploader_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # File details
    file_name = Column(String(255), nullable=False)
    file_path = Column(Text, nullable=False)
    file_size_bytes = Column(BigInteger, nullable=False)
    mime_type = Column(String(50), nullable=False)
    duration_seconds = Column(Integer, nullable=False)

    # Usage tracking
    used_by_prescriptions = Column(Integer, default=0)
    used_by_alarms = Column(Integer, default=0)

    # Status
    status = Column(SQLEnum(VoiceMessageStatus), default=VoiceMessageStatus.ACTIVE, index=True)

    # Metadata
    extra_data = Column(JSON, default={})
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())
    deleted_at = Column(DateTime(timezone=True))

    # Relationships
    uploader = relationship("User", back_populates="voice_messages")

    def __repr__(self):
        return f"<VoiceMessage {self.file_name} ({self.duration_seconds}s)>"


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), index=True)
    action = Column(SQLEnum(AuditAction), nullable=False, index=True)

    # Target entity
    entity_type = Column(String(50), nullable=False, index=True)
    entity_id = Column(UUID(as_uuid=True), nullable=False, index=True)

    # Changes (JSON diff)
    changes = Column(JSON)

    # Context
    ip_address = Column(String(45))  # IPv4/IPv6
    user_agent = Column(Text)

    # Timestamp (immutable)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)

    __table_args__ = (
        Index('idx_audit_entity', 'entity_type', 'entity_id'),
    )

    def __repr__(self):
        return f"<AuditLog {self.action} on {self.entity_type}:{self.entity_id}>"


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(255), nullable=False, unique=True, index=True)

    # Validity
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    revoked = Column(Boolean, default=False)
    revoked_at = Column(DateTime(timezone=True))

    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_used_at = Column(DateTime(timezone=True))
    ip_address = Column(String(45))  # IPv4/IPv6
    user_agent = Column(Text)

    # Relationships
    user = relationship("User", back_populates="refresh_tokens")

    def __repr__(self):
        return f"<RefreshToken for {self.user_id}>"


class Medication(Base):
    """Reference database of medications"""
    __tablename__ = "medications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Medication details
    name_commercial = Column(String(255), nullable=False, index=True)
    name_generic = Column(String(255), index=True)
    form = Column(SQLEnum(MedicationForm), nullable=False)
    
    # Information
    description = Column(Text)
    dosage_info = Column(Text)
    usage_instructions = Column(Text)
    side_effects = Column(Text)
    contraindications = Column(Text)
    
    # Visual
    image_url = Column(Text)
    
    # Classification
    category = Column(String(100), index=True)
    requires_prescription = Column(Boolean, default=True)
    
    # Metadata
    active = Column(Boolean, default=True, index=True)
    extra_data = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index('idx_medication_search', 'name_commercial', 'name_generic'),
    )

    def __repr__(self):
        return f"<Medication {self.name_commercial} ({self.form})>"


class DeviceToken(Base):
    """Store FCM device tokens for push notifications"""
    __tablename__ = "device_tokens"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Token details
    token = Column(String(255), nullable=False, unique=True, index=True)
    platform = Column(String(20), nullable=False)  # ios, android, web
    
    # Device info
    device_name = Column(String(255))
    device_model = Column(String(100))
    os_version = Column(String(50))
    app_version = Column(String(50))
    
    # Status
    active = Column(Boolean, default=True, index=True)
    last_used_at = Column(DateTime(timezone=True))
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    user = relationship("User", backref="device_tokens")

    def __repr__(self):
        return f"<DeviceToken {self.platform} for {self.user_id}>"


class StandardVoiceMessage(Base):
    """Pre-recorded standard voice messages for doctors"""
    __tablename__ = "standard_voice_messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Message details
    title = Column(String(255), nullable=False)
    description = Column(Text)
    language = Column(String(10), nullable=False, index=True)  # fr, ar, en
    
    # Context
    context = Column(String(100), index=True)  # morning, evening, with_meal, urgent, etc.
    category = Column(String(100), index=True)
    
    # File details
    file_path = Column(Text, nullable=False)
    file_size_bytes = Column(BigInteger, nullable=False)
    duration_seconds = Column(Integer, nullable=False)
    
    # Usage tracking
    usage_count = Column(Integer, default=0)
    
    # Status
    active = Column(Boolean, default=True, index=True)
    
    # Metadata
    extra_data = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index('idx_standard_voice_language_context', 'language', 'context', 'active'),
    )

    def __repr__(self):
        return f"<StandardVoiceMessage {self.title} ({self.language})>"


class Alert(Base):
    """Alert system for missed doses and other notifications"""
    __tablename__ = "alerts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Alert details
    alert_type = Column(SQLEnum(AlertType), nullable=False, index=True)
    priority = Column(SQLEnum(AlertPriority), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    
    # Target
    elder_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Recipients (tutors/doctors to notify)
    recipients = Column(JSON, nullable=False)  # [{user_id, role, channels}]
    
    # Related entities
    alarm_instance_id = Column(UUID(as_uuid=True), ForeignKey("alarm_instances.id", ondelete="SET NULL"), index=True)
    prescription_id = Column(UUID(as_uuid=True), ForeignKey("prescriptions.id", ondelete="SET NULL"), index=True)
    
    # Notification tracking
    sent_at = Column(DateTime(timezone=True))
    acknowledged_at = Column(DateTime(timezone=True))
    acknowledged_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    # Escalation
    escalation_level = Column(Integer, default=0)
    next_escalation_at = Column(DateTime(timezone=True))
    
    # Metadata
    extra_data = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    elder = relationship("User", foreign_keys=[elder_id])
    alarm_instance = relationship("AlarmInstance")
    prescription = relationship("Prescription")

    __table_args__ = (
        Index('idx_alert_processing', 'priority', 'sent_at', 'acknowledged_at'),
    )

    def __repr__(self):
        return f"<Alert {self.alert_type} ({self.priority}) for {self.elder_id}>"


class NotificationLog(Base):
    """Log all notifications sent via different channels"""
    __tablename__ = "notification_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Notification details
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    channel = Column(SQLEnum(NotificationChannel), nullable=False, index=True)
    status = Column(SQLEnum(NotificationStatus), default=NotificationStatus.PENDING, index=True)
    
    # Content
    title = Column(String(255))
    body = Column(Text, nullable=False)
    
    # Related entities
    alert_id = Column(UUID(as_uuid=True), ForeignKey("alerts.id", ondelete="SET NULL"), index=True)
    alarm_instance_id = Column(UUID(as_uuid=True), ForeignKey("alarm_instances.id", ondelete="SET NULL"), index=True)
    
    # Delivery tracking
    sent_at = Column(DateTime(timezone=True))
    delivered_at = Column(DateTime(timezone=True))
    read_at = Column(DateTime(timezone=True))
    failed_at = Column(DateTime(timezone=True))
    failure_reason = Column(Text)
    
    # Provider details (for SMS, email, etc.)
    provider = Column(String(50))
    provider_message_id = Column(String(255))
    
    # Metadata
    extra_data = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    user = relationship("User")
    alert = relationship("Alert")
    alarm_instance = relationship("AlarmInstance")

    __table_args__ = (
        Index('idx_notification_status', 'status', 'created_at'),
    )

    def __repr__(self):
        return f"<NotificationLog {self.channel} to {self.user_id} ({self.status})>"


class ManualConfirmation(Base):
    """Manual confirmations by tutors for medication intake"""
    __tablename__ = "manual_confirmations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Confirmation details
    alarm_instance_id = Column(UUID(as_uuid=True), ForeignKey("alarm_instances.id", ondelete="CASCADE"), nullable=False, index=True)
    elder_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    confirmed_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Details
    confirmed_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    reason = Column(Text, nullable=False)
    notes = Column(Text)
    
    # Metadata
    extra_data = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    alarm_instance = relationship("AlarmInstance")
    elder = relationship("User", foreign_keys=[elder_id])
    confirmer = relationship("User", foreign_keys=[confirmed_by])

    def __repr__(self):
        return f"<ManualConfirmation for {self.alarm_instance_id} by {self.confirmed_by}>"

"""SQLAlchemy ORM models.

NOTE: column attributes must NOT be named `metadata` — that name is reserved
by SQLAlchemy's declarative base. We use `details` (JSON) instead.
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, Boolean
from sqlalchemy.sql import func
from database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    modality = Column(String, index=True)          # AUDIO | IMAGE | VIDEO | TEXT
    filename = Column(String)
    file_hash = Column(String, index=True)
    result = Column(String, index=True)            # AUTHENTIC | DEEPFAKE | UNCERTAIN
    confidence = Column(Float)                      # 0.0 - 1.0
    processing_time_ms = Column(Float)
    file_size_bytes = Column(Integer)
    model_version = Column(String)
    details = Column(JSON, nullable=True)           # sample rate, duration, etc.
    user_id = Column(String, nullable=True)


class TrainingJob(Base):
    __tablename__ = "training_jobs"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String, unique=True, index=True)
    modality = Column(String, index=True)
    status = Column(String, default="pending")      # pending|running|completed|failed|aborted
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    total_samples = Column(Integer, default=0)
    processed_samples = Column(Integer, default=0)
    accuracy = Column(Float, nullable=True)
    loss = Column(Float, nullable=True)
    error_message = Column(String, nullable=True)
    details = Column(JSON, nullable=True)
    checkpoint_version = Column(String, nullable=True)


class ModelCheckpoint(Base):
    __tablename__ = "model_checkpoints"

    id = Column(Integer, primary_key=True, index=True)
    modality = Column(String, index=True)
    version = Column(String, unique=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    accuracy = Column(Float, nullable=True)
    checkpoint_path = Column(String)
    is_active = Column(Boolean, default=False, index=True)
    is_stable = Column(Boolean, default=True, index=True)
    details = Column(JSON, nullable=True)

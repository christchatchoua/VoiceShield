"""Pydantic request/response schemas."""
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime


# ---------- Analysis ----------
class AudioAnalysisResponse(BaseModel):
    result: str
    confidence: float
    model_version: str
    processing_time_ms: float
    metadata: Optional[Dict[str, Any]] = None


class ImageAnalysisResponse(BaseModel):
    result: str
    confidence: float
    model_version: str
    processing_time_ms: float
    metadata: Optional[Dict[str, Any]] = None


class VideoAnalysisResponse(BaseModel):
    result: str
    confidence: float
    model_version: str
    processing_time_ms: float
    frame_count: int = 0
    sampled_frames: int = 0
    metadata: Optional[Dict[str, Any]] = None


class TextAnalysisRequest(BaseModel):
    text: str


class TextAnalysisResponse(BaseModel):
    result: str
    confidence: float
    perplexity: float
    burstiness: float
    model_version: str
    processing_time_ms: float
    linguistic_features: Dict[str, Any]


# ---------- Audit ----------
class AuditLogEntry(BaseModel):
    id: int
    timestamp: datetime
    modality: str
    filename: str
    result: str
    confidence: float
    processing_time_ms: float
    file_size_bytes: int
    model_version: str

    class Config:
        from_attributes = True


class AuditLogResponse(BaseModel):
    logs: List[AuditLogEntry]
    total_count: int


# ---------- Auth ----------
class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


# ---------- Training / MLOps ----------
class TrainingStartRequest(BaseModel):
    modality: str
    real_path: Optional[str] = None
    fake_path: Optional[str] = None
    validation_split: float = 0.2


class TrainingJobStatus(BaseModel):
    job_id: str
    modality: str
    status: str
    progress: float
    total_samples: int = 0
    processed_samples: int = 0
    current_accuracy: Optional[float] = None
    current_loss: Optional[float] = None
    flagged_samples: int = 0
    samples_per_second: Optional[float] = None
    eta_seconds: Optional[float] = None
    error_message: Optional[str] = None


class RollbackRequest(BaseModel):
    modality: str
    target_version: Optional[str] = None  # None -> previous stable checkpoint


class RollbackResponse(BaseModel):
    success: bool
    message: str
    active_version: Optional[str] = None
    timestamp: datetime


class CheckpointInfo(BaseModel):
    version: str
    modality: str
    created_at: datetime
    accuracy: Optional[float]
    is_active: bool
    is_stable: bool

    class Config:
        from_attributes = True

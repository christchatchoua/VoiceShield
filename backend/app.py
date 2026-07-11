"""VoiceShield Enterprise — FastAPI application."""
import os
import io
import csv
import json
import time
import hashlib
import asyncio
import tempfile
from datetime import datetime
from contextlib import asynccontextmanager

from fastapi import (FastAPI, UploadFile, File, Depends, HTTPException,
                     WebSocket, WebSocketDisconnect, Query)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse

from config import settings
from database import init_db, SessionLocal
from models import AuditLog
import schemas
import auth
import checkpoints
import training_manager as tm

from ml.audio.model import get_detector as audio_detector
from ml.image.model import get_detector as image_detector
from ml.video.model import get_detector as video_detector
from ml.text.model import get_detector as text_detector


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    print("VoiceShield Enterprise online.")
    yield
    print("VoiceShield Enterprise shutting down.")


app = FastAPI(title=settings.api_title, version=settings.api_version, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)


# ---------- helpers ----------
async def _save_upload(file: UploadFile, suffix: str) -> tuple[str, bytes]:
    content = await file.read()
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(413, "File exceeds maximum upload size.")
    path = os.path.join(tempfile.gettempdir(),
                        f"vs_{hashlib.md5(os.urandom(16)).hexdigest()}{suffix}")
    with open(path, "wb") as f:
        f.write(content)
    return path, content


def _write_audit(modality, filename, content_bytes, result):
    db = SessionLocal()
    try:
        db.add(AuditLog(
            timestamp=datetime.utcnow(), modality=modality, filename=filename,
            file_hash=hashlib.sha256(content_bytes).hexdigest(),
            result=result.get("result", "UNCERTAIN"),
            confidence=result.get("confidence", 0.0),
            processing_time_ms=result.get("processing_time_ms", 0.0),
            file_size_bytes=len(content_bytes),
            model_version=result.get("model_version", "unknown"),
            details=result.get("metadata") or result.get("linguistic_features") or {},
        ))
        db.commit()
    finally:
        db.close()


# ---------- analysis ----------
@app.post("/api/v1/analyze/audio", response_model=schemas.AudioAnalysisResponse)
async def analyze_audio(file: UploadFile = File(...)):
    path, content = await _save_upload(file, ".wav")
    try:
        result = audio_detector().predict(path)
        _write_audit("AUDIO", file.filename, content, result)
        return schemas.AudioAnalysisResponse(
            result=result["result"], confidence=result["confidence"],
            model_version=result.get("model_version", "unknown"),
            processing_time_ms=result.get("processing_time_ms", 0.0),
            metadata=result.get("metadata"))
    finally:
        if os.path.exists(path):
            os.remove(path) 


@app.post("/api/v1/analyze/image", response_model=schemas.ImageAnalysisResponse)
async def analyze_image(file: UploadFile = File(...)):
    path, content = await _save_upload(file, ".png")
    try:
        result = image_detector().predict(path)
        _write_audit("IMAGE", file.filename, content, result)
        return schemas.ImageAnalysisResponse(
            result=result["result"], confidence=result["confidence"],
            model_version=result.get("model_version", "unknown"),
            processing_time_ms=result.get("processing_time_ms", 0.0),
            metadata=result.get("metadata"))
    finally:
        if os.path.exists(path):
            os.remove(path)


@app.post("/api/v1/analyze/video", response_model=schemas.VideoAnalysisResponse)
async def analyze_video(file: UploadFile = File(...), sample_fps: int = 2):
    path, content = await _save_upload(file, ".mp4")
    try:
        result = video_detector().predict(path, sample_fps=sample_fps)
        _write_audit("VIDEO", file.filename, content, result)
        return schemas.VideoAnalysisResponse(
            result=result["result"], confidence=result["confidence"],
            model_version=result.get("model_version", "unknown"),
            processing_time_ms=result.get("processing_time_ms", 0.0),
            frame_count=result.get("frame_count", 0),
            sampled_frames=result.get("sampled_frames", 0),
            metadata=result.get("metadata"))
    finally:
        if os.path.exists(path):
            try:
                os.remove(path)
            except PermissionError:
                pass  # Windows file lock; temp file will be cleaned up by OS later

@app.post("/api/v1/analyze/text", response_model=schemas.TextAnalysisResponse)
async def analyze_text(req: schemas.TextAnalysisRequest):
    if not req.text or len(req.text.strip()) < 20:
        raise HTTPException(400, "Provide at least ~20 characters of text.")
    result = text_detector().predict(req.text)
    _write_audit("TEXT", "text_input", req.text.encode(), result)
    return schemas.TextAnalysisResponse(
        result=result["result"], confidence=result["confidence"],
        perplexity=result.get("perplexity", -1.0),
        burstiness=result.get("burstiness", 0.0),
        model_version=result.get("model_version", "unknown"),
        processing_time_ms=result.get("processing_time_ms", 0.0),
        linguistic_features=result.get("linguistic_features", {}))


# ---------- audit log ----------
@app.get("/api/v1/audit/logs", response_model=schemas.AuditLogResponse)
async def get_audit_logs(modality: str = None, result: str = None,
                         limit: int = Query(100, le=1000), offset: int = 0):
    db = SessionLocal()
    try:
        q = db.query(AuditLog)
        if modality:
            q = q.filter(AuditLog.modality == modality.upper())
        if result:
            q = q.filter(AuditLog.result == result.upper())
        total = q.count()
        rows = q.order_by(AuditLog.timestamp.desc()).offset(offset).limit(limit).all()
        return schemas.AuditLogResponse(
            logs=[schemas.AuditLogEntry.model_validate(r) for r in rows],
            total_count=total)
    finally:
        db.close()


@app.get("/api/v1/audit/export")
async def export_audit_csv(modality: str = None, result: str = None):
    """Export the audit log as a CSV download."""
    db = SessionLocal()
    try:
        q = db.query(AuditLog)
        if modality:
            q = q.filter(AuditLog.modality == modality.upper())
        if result:
            q = q.filter(AuditLog.result == result.upper())
        rows = q.order_by(AuditLog.timestamp.desc()).all()
    finally:
        db.close()

    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "timestamp", "modality", "filename", "result",
                "confidence", "processing_time_ms", "file_size_bytes", "model_version"])
    for r in rows:
        w.writerow([r.id, r.timestamp, r.modality, r.filename, r.result,
                    r.confidence, r.processing_time_ms, r.file_size_bytes, r.model_version])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]), media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=voiceshield_audit.csv"})


# ---------- auth ----------
@app.post("/api/v1/auth/login", response_model=schemas.TokenResponse)
async def login(req: schemas.LoginRequest):
    if not auth.authenticate_admin(req.username, req.password):
        raise HTTPException(401, "Invalid credentials")
    token = auth.create_access_token(req.username)
    return schemas.TokenResponse(
        access_token=token, expires_in=settings.access_token_expire_minutes * 60)


# ---------- admin / MLOps (protected) ----------
@app.post("/api/v1/admin/training/start")
async def start_training(req: schemas.TrainingStartRequest,
                         admin: str = Depends(auth.require_admin)):
    return tm.start_training(req.modality, req.real_path, req.fake_path,
                             req.validation_split)


@app.get("/api/v1/admin/training/status/{job_id}", response_model=schemas.TrainingJobStatus)
async def training_status(job_id: str, admin: str = Depends(auth.require_admin)):
    st = tm.get_status(job_id)
    if st is None:
        raise HTTPException(404, "Job not found")
    return schemas.TrainingJobStatus(**{k: st.get(k) for k in
        schemas.TrainingJobStatus.model_fields})


@app.get("/api/v1/admin/training/jobs")
async def training_jobs(admin: str = Depends(auth.require_admin)):
    return tm.list_jobs()


@app.post("/api/v1/admin/training/abort/{job_id}")
async def abort_training(job_id: str, admin: str = Depends(auth.require_admin)):
    ok = tm.abort(job_id)
    if not ok:
        raise HTTPException(404, "Job not found or already finished")
    return {"success": True, "job_id": job_id, "status": "aborting"}


@app.post("/api/v1/admin/rollback", response_model=schemas.RollbackResponse)
async def rollback(req: schemas.RollbackRequest, admin: str = Depends(auth.require_admin)):
    ok, msg, version = checkpoints.rollback(req.modality, req.target_version)
    return schemas.RollbackResponse(success=ok, message=msg, active_version=version,
                                    timestamp=datetime.utcnow())


@app.get("/api/v1/admin/checkpoints")
async def list_checkpoints(modality: str = None, admin: str = Depends(auth.require_admin)):
    rows = checkpoints.list_checkpoints(modality)
    return [schemas.CheckpointInfo.model_validate(r) for r in rows]


@app.get("/api/v1/admin/system/stats")
async def system_stats(admin: str = Depends(auth.require_admin)):
    db = SessionLocal()
    try:
        total = db.query(AuditLog).count()
        authentic = db.query(AuditLog).filter(AuditLog.result == "AUTHENTIC").count()
        deepfake = db.query(AuditLog).filter(AuditLog.result == "DEEPFAKE").count()
    finally:
        db.close()
    active = {m: checkpoints.get_active(m)[1] for m in ("audio", "image", "video")}
    return {
        "total_analyses": total, "authentic": authentic, "deepfake": deepfake,
        "uncertain": total - authentic - deepfake,
        "active_models": active, "api_version": settings.api_version,
        "active_training_jobs": [j for j in tm.list_jobs()
                                 if j["status"] in ("running", "pending", "aborting")],
    }


# Public lightweight stats for the landing header (no auth).
@app.get("/api/v1/stats/public")
async def public_stats():
    db = SessionLocal()
    try:
        total = db.query(AuditLog).count()
    finally:
        db.close()
    return {"total_analyses": total, "api_version": settings.api_version}


# ---------- WebSocket: live training telemetry ----------
@app.websocket("/ws/training/{job_id}")
async def ws_training(websocket: WebSocket, job_id: str):
    await websocket.accept()
    terminal = {"completed", "failed", "aborted"}
    try:
        while True:
            st = tm.get_status(job_id)
            if st is None:
                await websocket.send_json({"error": "job not found", "job_id": job_id})
                break
            await websocket.send_json(st)
            if st.get("status") in terminal:
                break
            await asyncio.sleep(0.5)
    except WebSocketDisconnect:
        return
    finally:
        try:
            await websocket.close()
        except Exception:
            pass


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "VoiceShield Enterprise",
            "version": settings.api_version}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.api_host, port=settings.api_port)

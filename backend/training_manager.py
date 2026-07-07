"""In-memory training job manager.

Runs training in a background thread, exposes live state (for WebSocket
telemetry), and supports one-click abort. Each job updates a shared registry
that the /ws/training/{job_id} endpoint streams to the admin console.
"""
import threading
import time
import uuid
from datetime import datetime
from typing import Dict, Any, Optional

_jobs: Dict[str, Dict[str, Any]] = {}
_events: Dict[str, threading.Event] = {}
_lock = threading.Lock()

_TRAINERS = {
    "audio": ("ml.audio.train", "train_audio_model"),
    "image": ("ml.image.train", "train_image_model"),
    "video": ("ml.video.train", "train_video_model"),
}


def _now():
    return datetime.utcnow().isoformat()


def _set(job_id: str, **kw):
    with _lock:
        if job_id in _jobs:
            _jobs[job_id].update(kw)


def get_status(job_id: str) -> Optional[Dict[str, Any]]:
    with _lock:
        return dict(_jobs[job_id]) if job_id in _jobs else None


def list_jobs():
    with _lock:
        return [dict(v) for v in _jobs.values()]


def abort(job_id: str) -> bool:
    ev = _events.get(job_id)
    if ev is None:
        return False
    ev.set()
    _set(job_id, status="aborting")
    return True


def _run(job_id: str, modality: str, kwargs: Dict[str, Any]):
    start = time.time()
    module_name, fn_name = _TRAINERS[modality]
    try:
        mod = __import__(module_name, fromlist=[fn_name])
        train_fn = getattr(mod, fn_name)
    except Exception as e:
        _set(job_id, status="failed", error_message=f"trainer import failed: {e}",
             completed_at=_now())
        return

    def progress_cb(processed, total, accuracy, loss, flagged):
        elapsed = max(time.time() - start, 1e-6)
        rate = processed / elapsed
        remaining = (total - processed) / rate if rate > 0 else None
        _set(job_id, processed_samples=processed, total_samples=total,
             progress=(processed / total) if total else 0.0,
             current_accuracy=accuracy, current_loss=loss,
             flagged_samples=flagged, samples_per_second=round(rate, 2),
             eta_seconds=round(remaining, 1) if remaining else None,
             status="running")

    ev = _events[job_id]
    _set(job_id, status="running")
    try:
        result = train_fn(progress_cb=progress_cb, abort_event=ev, **kwargs)
    except Exception as e:
        _set(job_id, status="failed", error_message=str(e), completed_at=_now())
        return

    status = result.get("status", "completed")
    final = "aborted" if status == "aborted" else (
        "completed" if status == "completed" else "failed")
    _set(job_id, status=final, completed_at=_now(),
         current_accuracy=result.get("accuracy", _jobs[job_id].get("current_accuracy")),
         error_message=result.get("error"),
         result=result, progress=1.0 if final == "completed" else _jobs[job_id].get("progress", 0.0))


def start_training(modality: str, real_path=None, fake_path=None,
                   validation_split=0.2) -> Dict[str, Any]:
    modality = modality.lower()
    if modality not in _TRAINERS:
        return {"error": f"Training not supported for '{modality}'. "
                         f"Options: {list(_TRAINERS)}"}
    job_id = f"{modality}-{uuid.uuid4().hex[:8]}"
    kwargs = {"validation_split": validation_split}
    if real_path:
        kwargs["real_path"] = real_path
    if fake_path:
        kwargs["fake_path"] = fake_path

    with _lock:
        _jobs[job_id] = {
            "job_id": job_id, "modality": modality, "status": "pending",
            "progress": 0.0, "total_samples": 0, "processed_samples": 0,
            "current_accuracy": None, "current_loss": None, "flagged_samples": 0,
            "samples_per_second": None, "eta_seconds": None,
            "error_message": None, "started_at": _now(),
        }
    _events[job_id] = threading.Event()

    t = threading.Thread(target=_run, args=(job_id, modality, kwargs), daemon=True)
    t.start()
    return {"job_id": job_id, "status": "started", "modality": modality}

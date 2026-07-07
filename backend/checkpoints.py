"""Model checkpoint registry — enables versioning and emergency rollback."""
import os
import uuid
from datetime import datetime
from database import SessionLocal
from models import ModelCheckpoint
from config import settings


def _ext(modality: str) -> str:
    return "pkl" if modality == "audio" else "pt"


def new_version(modality: str) -> str:
    stamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    return f"{modality}-{stamp}-{uuid.uuid4().hex[:6]}"


def checkpoint_path(modality: str, version: str) -> str:
    d = os.path.join(settings.checkpoints_dir, modality)
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, f"{version}.{_ext(modality)}")


def register(modality: str, version: str, path: str, accuracy=None,
             is_stable: bool = True, activate: bool = True, details=None) -> str:
    db = SessionLocal()
    try:
        if activate:
            for c in db.query(ModelCheckpoint).filter(
                ModelCheckpoint.modality == modality,
                ModelCheckpoint.is_active.is_(True),
            ).all():
                c.is_active = False
        cp = ModelCheckpoint(
            modality=modality, version=version, checkpoint_path=path,
            accuracy=accuracy, is_active=activate, is_stable=is_stable,
            details=details or {},
        )
        db.add(cp)
        db.commit()
        return version
    finally:
        db.close()


def get_active(modality: str):
    """Return (path, version) of the active checkpoint, or (None, None)."""
    db = SessionLocal()
    try:
        cp = (
            db.query(ModelCheckpoint)
            .filter(ModelCheckpoint.modality == modality, ModelCheckpoint.is_active.is_(True))
            .order_by(ModelCheckpoint.created_at.desc())
            .first()
        )
        if cp and os.path.exists(cp.checkpoint_path):
            return cp.checkpoint_path, cp.version
        return None, None
    finally:
        db.close()


def list_checkpoints(modality: str = None):
    db = SessionLocal()
    try:
        q = db.query(ModelCheckpoint)
        if modality:
            q = q.filter(ModelCheckpoint.modality == modality)
        return q.order_by(ModelCheckpoint.created_at.desc()).all()
    finally:
        db.close()


def rollback(modality: str, target_version: str = None):
    """Activate a previous (stable) checkpoint. Returns (ok, message, version)."""
    db = SessionLocal()
    try:
        q = db.query(ModelCheckpoint).filter(ModelCheckpoint.modality == modality)
        target = None
        if target_version:
            target = q.filter(ModelCheckpoint.version == target_version).first()
            if target is None:
                return False, f"Checkpoint {target_version} not found.", None
        else:
            stables = q.filter(ModelCheckpoint.is_stable.is_(True)).order_by(
                ModelCheckpoint.created_at.desc()
            ).all()
            for c in stables:
                if not c.is_active:
                    target = c
                    break
            if target is None and stables:
                target = stables[0]
        if target is None:
            return False, "No stable checkpoint available to roll back to.", None
        for c in q.filter(ModelCheckpoint.is_active.is_(True)).all():
            c.is_active = False
        target.is_active = True
        db.commit()
        return True, f"{modality} rolled back to {target.version}", target.version
    finally:
        db.close()

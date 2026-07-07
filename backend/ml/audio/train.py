"""Audio model training.

`train_audio_model` accepts an optional `progress_cb(processed, total, accuracy,
loss, flagged)` and an `abort_event` (threading.Event). This is what the MLOps
console streams over WebSocket and what the abort button trips.
"""
import os
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, log_loss, precision_score, recall_score, f1_score
import joblib

from config import settings
from .features import extract_features
import checkpoints

AUDIO_EXT = (".wav", ".mp3", ".flac", ".ogg", ".m4a")


def _list_audio(folder):
    if not os.path.isdir(folder):
        return []
    return [os.path.join(folder, f) for f in os.listdir(folder)
            if f.lower().endswith(AUDIO_EXT)]


def train_audio_model(real_path=None, fake_path=None, validation_split=0.2,
                      progress_cb=None, abort_event=None):
    real_path = real_path or settings.audio_real_path
    fake_path = fake_path or settings.audio_fake_path

    real_files = _list_audio(real_path)
    fake_files = _list_audio(fake_path)
    total = len(real_files) + len(fake_files)
    if total == 0:
        return {"status": "failed", "error": "No audio files found in dataset paths."}

    X, y, flagged, processed = [], [], 0, 0

    for label, files in ((0, real_files), (1, fake_files)):
        for fpath in files:
            if abort_event is not None and abort_event.is_set():
                return {"status": "aborted", "processed": processed, "total": total}
            feats = extract_features(fpath)
            processed += 1
            if feats is None:
                flagged += 1
            else:
                X.append(feats)
                y.append(label)
            if progress_cb and (processed % 5 == 0 or processed == total):
                progress_cb(processed, total, None, None, flagged)

    if len(set(y)) < 2 or len(X) < 4:
        return {"status": "failed",
                "error": "Need both classes and >=4 usable samples.",
                "usable": len(X), "flagged": flagged}

    X = np.array(X)
    y = np.array(y)
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=validation_split, random_state=42, stratify=y)

    model = RandomForestClassifier(n_estimators=200, max_depth=24, n_jobs=-1,
                                   class_weight="balanced", random_state=42)
    model.fit(X_tr, y_tr)

    pred = model.predict(X_te)
    proba = model.predict_proba(X_te)
    acc = float(accuracy_score(y_te, pred))
    try:
        loss = float(log_loss(y_te, proba, labels=[0, 1]))
    except Exception:
        loss = None
    metrics = {
        "accuracy": acc,
        "precision": float(precision_score(y_te, pred, zero_division=0)),
        "recall": float(recall_score(y_te, pred, zero_division=0)),
        "f1": float(f1_score(y_te, pred, zero_division=0)),
        "loss": loss,
    }
    if progress_cb:
        progress_cb(total, total, acc, loss, flagged)

    # Save as a versioned checkpoint and activate it.
    version = checkpoints.new_version("audio")
    cpath = checkpoints.checkpoint_path("audio", version)
    joblib.dump(model, cpath)
    joblib.dump(model, settings.audio_model_path)  # keep canonical path in sync
    checkpoints.register("audio", version, cpath, accuracy=acc,
                         is_stable=True, activate=True, details=metrics)

    return {"status": "completed", "version": version, "flagged_samples": flagged,
            "usable_samples": len(X), "total_samples": total, **metrics}


if __name__ == "__main__":
    print(train_audio_model())

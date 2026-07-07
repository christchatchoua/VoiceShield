"""Audio deepfake detector — loads the active trained checkpoint."""
import time
import joblib
import numpy as np
from .features import extract_features, get_metadata
import checkpoints
from config import settings


class AudioDetector:
    def __init__(self):
        self.model = None
        self.version = None
        self._load_active()

    def _load_active(self):
        path, version = checkpoints.get_active("audio")
        if path is None:
            # fall back to legacy canonical path if present
            import os
            if os.path.exists(settings.audio_model_path):
                path, version = settings.audio_model_path, "legacy"
        if path:
            try:
                self.model = joblib.load(path)
                self.version = version
            except Exception as e:
                print(f"[audio.model] failed to load {path}: {e}")
                self.model, self.version = None, None

    def _refresh_if_changed(self):
        _, version = checkpoints.get_active("audio")
        if version != self.version:
            self._load_active()

    def predict(self, audio_path: str) -> dict:
        start = time.time()
        self._refresh_if_changed()
        if self.model is None:
            return {
                "result": "UNCERTAIN", "confidence": 0.0,
                "model_version": "untrained",
                "error": "No trained audio model. Train one in the admin console first.",
                "metadata": {}, "processing_time_ms": (time.time() - start) * 1000,
            }
        feats = extract_features(audio_path)
        if feats is None:
            return {
                "result": "UNCERTAIN", "confidence": 0.0,
                "model_version": self.version or "unknown",
                "error": "Could not extract features (file too short or corrupt).",
                "metadata": {}, "processing_time_ms": (time.time() - start) * 1000,
            }
        proba = self.model.predict_proba([feats])[0]
        fake_p = float(proba[1]) if len(proba) > 1 else float(proba[0])
        margin = abs(fake_p - 0.5) * 2
        if margin < settings.uncertain_margin:
            result = "UNCERTAIN"
        else:
            result = "DEEPFAKE" if fake_p >= 0.5 else "AUTHENTIC"
        confidence = fake_p if result == "DEEPFAKE" else 1 - fake_p
        return {
            "result": result, "confidence": round(float(confidence), 4),
            "model_version": self.version or "unknown",
            "metadata": get_metadata(audio_path),
            "processing_time_ms": round((time.time() - start) * 1000, 2),
        }


_detector = None


def get_detector() -> AudioDetector:
    global _detector
    if _detector is None:
        _detector = AudioDetector()
    return _detector

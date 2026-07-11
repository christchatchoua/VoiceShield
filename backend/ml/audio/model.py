"""Pretrained audio deepfake detector using Hugging Face Wav2Vec2."""
import time
import numpy as np
import soundfile as sf
from transformers import pipeline

_detector_instance = None


def _resample(audio_array, orig_sr, target_sr=16000):
    if orig_sr == target_sr:
        return audio_array.astype(np.float32)
    duration = len(audio_array) / orig_sr
    target_len = int(duration * target_sr)
    resampled = np.interp(
        np.linspace(0, len(audio_array), target_len, endpoint=False),
        np.arange(len(audio_array)),
        audio_array
    )
    return resampled.astype(np.float32)


class AudioDetector:
    def __init__(self):
        self.pipe = pipeline(
            "audio-classification",
            model="MelodyMachine/Deepfake-audio-detection-V2"
        )
        self.model_version = "pretrained-wav2vec2-deepfake-v2"

    def predict(self, path: str) -> dict:
        start = time.time()
        audio_array, sr = sf.read(path)
        if audio_array.ndim > 1:
            audio_array = audio_array.mean(axis=1)  # stereo -> mono
        audio_array = audio_array.astype(np.float32)
        audio_array = _resample(audio_array, sr, target_sr=16000)

        preds = self.pipe({"raw": audio_array, "sampling_rate": 16000})
        top = max(preds, key=lambda x: x["score"])
        label = top["label"].lower()
        is_fake = "fake" in label or "spoof" in label
        result = "DEEPFAKE" if is_fake else "AUTHENTIC"
        confidence = top["score"]
        elapsed_ms = (time.time() - start) * 1000

        return {
            "result": result,
            "confidence": confidence,
            "model_version": self.model_version,
            "processing_time_ms": elapsed_ms,
            "metadata": {"raw_scores": preds},
        }


def get_detector():
    global _detector_instance
    if _detector_instance is None:
        _detector_instance = AudioDetector()
    return _detector_instance
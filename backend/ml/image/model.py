"""Pretrained image deepfake detector using Hugging Face."""
import time
from transformers import pipeline

_detector_instance = None

class ImageDetector:
    def __init__(self):
        self.pipe = pipeline(
            "image-classification",
            model="prithivMLmods/deepfake-detector-model-v1"
        )
        self.model_version = "pretrained-deepfake-detector-v1"

    def predict(self, path: str) -> dict:
        start = time.time()
        preds = self.pipe(path)
        top = max(preds, key=lambda x: x["score"])
        label = top["label"].lower()
        is_fake = "fake" in label or "deepfake" in label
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
        _detector_instance = ImageDetector()
    return _detector_instance
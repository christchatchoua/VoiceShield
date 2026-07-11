"""Pretrained AI-text detector using Hugging Face."""
import time
from transformers import pipeline

_detector_instance = None

class TextDetector:
    def __init__(self):
        self.pipe = pipeline(
            "text-classification",
            model="Hello-SimpleAI/chatgpt-detector-roberta"
        )
        self.model_version = "pretrained-chatgpt-detector-roberta"

    def predict(self, text: str) -> dict:
        start = time.time()
        preds = self.pipe(text, truncation=True)
        top = preds[0]
        label = top["label"].lower()
        is_fake = "fake" in label or "chatgpt" in label or "ai" in label
        result = "DEEPFAKE" if is_fake else "AUTHENTIC"
        confidence = top["score"]
        elapsed_ms = (time.time() - start) * 1000

        return {
            "result": result,
            "confidence": confidence,
            "perplexity": -1.0,   # not computed by this pretrained model
            "burstiness": 0.0,    # not computed by this pretrained model
            "model_version": self.model_version,
            "processing_time_ms": elapsed_ms,
            "linguistic_features": {"raw_label": top["label"], "raw_score": top["score"]},
        }

def get_detector():
    global _detector_instance
    if _detector_instance is None:
        _detector_instance = TextDetector()
    return _detector_instance
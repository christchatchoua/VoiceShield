"""Pretrained video deepfake detector — samples frames, reuses image model."""
import os
import time
import tempfile
import cv2
from ml.image.model import get_detector as get_image_detector

_detector_instance = None

class VideoDetector:
    def __init__(self):
        self.image_detector = get_image_detector()
        self.model_version = "pretrained-deepfake-detector-v1-video"

    def predict(self, path: str, sample_fps: int = 2) -> dict:
        start = time.time()
        cap = cv2.VideoCapture(path)
        native_fps = cap.get(cv2.CAP_PROP_FPS) or 30
        frame_interval = max(1, int(native_fps / sample_fps))

        frame_count = 0
        sampled_frames = 0
        fake_votes = 0
        confidences = []

        while True:
            ret, frame = cap.read()
            if not ret:
                break
            if frame_count % frame_interval == 0:
                tmp_path = os.path.join(tempfile.gettempdir(), f"vs_frame_{frame_count}.jpg")
                cv2.imwrite(tmp_path, frame)
                preds = self.image_detector.pipe(tmp_path)
                top = max(preds, key=lambda x: x["score"])
                if "fake" in top["label"].lower():
                    fake_votes += 1
                confidences.append(top["score"])
                sampled_frames += 1
                try:
                    os.remove(tmp_path)
                except PermissionError:
                    pass
            frame_count += 1
        cap.release()

        result = "DEEPFAKE" if sampled_frames and fake_votes / sampled_frames > 0.5 else "AUTHENTIC"
        confidence = sum(confidences) / len(confidences) if confidences else 0.0
        elapsed_ms = (time.time() - start) * 1000

        return {
            "result": result,
            "confidence": confidence,
            "model_version": self.model_version,
            "processing_time_ms": elapsed_ms,
            "frame_count": frame_count,
            "sampled_frames": sampled_frames,
            "metadata": {"fake_vote_ratio": fake_votes / sampled_frames if sampled_frames else 0},
        }

def get_detector():
    global _detector_instance
    if _detector_instance is None:
        _detector_instance = VideoDetector()
    return _detector_instance
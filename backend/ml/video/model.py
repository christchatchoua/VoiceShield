"""Video deepfake detector.

Samples frames; if a trained image CNN checkpoint exists it scores faces/frames
with it and aggregates, otherwise a sharpness/consistency baseline runs
(labelled 'untrained-baseline')."""
import time
import numpy as np


def get_detector():
    return VideoDetector()


class VideoDetector:
    def predict(self, video_path: str, sample_fps: int = 2,
                detect_faces: bool = True) -> dict:
        start = time.time()
        try:
            import cv2
        except Exception as e:
            return {"result": "UNCERTAIN", "confidence": 0.0,
                    "model_version": "video-error",
                    "error": f"opencv required: {e}", "frame_count": 0,
                    "sampled_frames": 0, "metadata": {},
                    "processing_time_ms": (time.time() - start) * 1000}

        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS) or 30
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        interval = max(1, int(fps / max(1, sample_fps)))

        # Try to reuse a trained image CNN for per-frame scoring.
        scorer = None
        try:
            from ml.image.model import _try_load_cnn, _cnn_predict, _baseline_predict  # noqa
            import ml.image.model as im
            if im._try_load_cnn():
                scorer = "cnn"
        except Exception:
            scorer = None

        scores, idx, sampled = [], 0, 0
        import tempfile, os
        while cap.isOpened():
            ok, frame = cap.read()
            if not ok:
                break
            if idx % interval == 0:
                if scorer == "cnn":
                    tmp = os.path.join(tempfile.gettempdir(), "vs_frame.jpg")
                    cv2.imwrite(tmp, frame)
                    import ml.image.model as im
                    p, _ = im._cnn_predict(tmp)
                    scores.append(p)
                else:
                    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                    lap = cv2.Laplacian(gray, cv2.CV_64F).var()
                    scores.append(float(np.clip(1.0 - lap / 600.0, 0, 1)))
                sampled += 1
            idx += 1
        cap.release()

        if not scores:
            return {"result": "UNCERTAIN", "confidence": 0.0,
                    "model_version": "video-empty", "frame_count": frame_count,
                    "sampled_frames": 0, "metadata": {},
                    "processing_time_ms": (time.time() - start) * 1000}

        mean = float(np.mean(scores))
        std = float(np.std(scores))
        mode = "cnn-frames" if scorer == "cnn" else "untrained-baseline"
        if mode != "cnn-frames":
            result = "UNCERTAIN"
        else:
            margin = abs(mean - 0.5) * 2
            result = "UNCERTAIN" if margin < 0.1 else (
                "DEEPFAKE" if mean >= 0.5 else "AUTHENTIC")
        confidence = mean if mean >= 0.5 else 1 - mean
        return {
            "result": result, "confidence": round(confidence, 4),
            "model_version": f"video-{mode}",
            "frame_count": frame_count, "sampled_frames": sampled,
            "metadata": {"frame_consistency": round(1 - std, 4), "mode": mode},
            "processing_time_ms": round((time.time() - start) * 1000, 2),
        }

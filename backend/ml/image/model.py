"""Image deepfake detector.

If a trained CNN checkpoint exists (resnet18 fine-tuned via train.py), it is
used. Otherwise a frequency-domain (FFT) baseline runs — clearly labelled as
'untrained-baseline' so its verdicts are read as illustrative, not reliable.
"""
import time
import numpy as np
import checkpoints

_torch = None
_model = None
_loaded_version = None
_transform = None


def _try_load_cnn():
    global _torch, _model, _loaded_version, _transform
    path, version = checkpoints.get_active("image")
    if path is None:
        _model, _loaded_version = None, None
        return False
    if version == _loaded_version and _model is not None:
        return True
    try:
        import torch
        from torchvision import models, transforms
        _torch = torch
        net = models.resnet18(weights=None)
        net.fc = torch.nn.Linear(net.fc.in_features, 2)
        net.load_state_dict(torch.load(path, map_location="cpu"))
        net.eval()
        _model = net
        _loaded_version = version
        _transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ])
        return True
    except Exception as e:
        print(f"[image.model] CNN load failed, using baseline: {e}")
        _model, _loaded_version = None, None
        return False


def _cnn_predict(image_path):
    from PIL import Image
    img = Image.open(image_path).convert("RGB")
    x = _transform(img).unsqueeze(0)
    with _torch.no_grad():
        logits = _model(x)
        prob = _torch.softmax(logits, dim=1)[0]
    fake_p = float(prob[1])
    return fake_p, "cnn"


def _baseline_predict(image_path):
    """FFT high-frequency energy heuristic. ILLUSTRATIVE ONLY."""
    from PIL import Image
    img = np.array(Image.open(image_path).convert("L"), dtype=np.float32)
    f = np.fft.fftshift(np.fft.fft2(img))
    mag = np.abs(f)
    h, w = mag.shape
    cy, cx = h // 2, w // 2
    r = min(h, w) // 4
    yy, xx = np.ogrid[:h, :w]
    high = mag[(yy - cy) ** 2 + (xx - cx) ** 2 > r * r].sum()
    ratio = high / (mag.sum() + 1e-9)
    fake_p = float(np.clip((ratio - 0.55) / 0.25 + 0.5, 0.0, 1.0))
    return fake_p, "untrained-baseline"


class ImageDetector:
    def predict(self, image_path: str) -> dict:
        start = time.time()
        try:
            if _try_load_cnn():
                fake_p, mode = _cnn_predict(image_path)
                version = _loaded_version
            else:
                fake_p, mode = _baseline_predict(image_path)
                version = "untrained-baseline"
            margin = abs(fake_p - 0.5) * 2
            if mode != "cnn" or margin < 0.1:
                result = "UNCERTAIN" if mode != "cnn" else (
                    "DEEPFAKE" if fake_p >= 0.5 else "AUTHENTIC")
            else:
                result = "DEEPFAKE" if fake_p >= 0.5 else "AUTHENTIC"
            confidence = fake_p if fake_p >= 0.5 else 1 - fake_p
            return {
                "result": result, "confidence": round(float(confidence), 4),
                "model_version": f"image-{mode}-{version}",
                "metadata": {"mode": mode},
                "processing_time_ms": round((time.time() - start) * 1000, 2),
            }
        except Exception as e:
            return {"result": "UNCERTAIN", "confidence": 0.0,
                    "model_version": "image-error", "error": str(e),
                    "metadata": {}, "processing_time_ms": (time.time() - start) * 1000}


def get_detector():
    return ImageDetector()

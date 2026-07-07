"""Video model training: extracts sampled frames from videos, then fine-tunes
resnet18 on the frames (shares the image architecture)."""
import os
import checkpoints
from config import settings

VID_EXT = (".mp4", ".avi", ".mov", ".mkv", ".webm")


def _extract_frames(src_dir, dst_dir, per_video=10):
    import cv2
    os.makedirs(dst_dir, exist_ok=True)
    n = 0
    if not os.path.isdir(src_dir):
        return 0
    for fname in os.listdir(src_dir):
        if not fname.lower().endswith(VID_EXT):
            continue
        cap = cv2.VideoCapture(os.path.join(src_dir, fname))
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
        step = max(1, total // per_video)
        idx = saved = 0
        while cap.isOpened() and saved < per_video:
            ok, frame = cap.read()
            if not ok:
                break
            if idx % step == 0:
                cv2.imwrite(os.path.join(dst_dir, f"{os.path.splitext(fname)[0]}_{saved}.jpg"), frame)
                saved += 1
                n += 1
            idx += 1
        cap.release()
    return n


def train_video_model(real_path=None, fake_path=None, validation_split=0.2,
                      epochs=5, progress_cb=None, abort_event=None):
    real_path = real_path or settings.video_real_path
    fake_path = fake_path or settings.video_fake_path
    frames_root = os.path.join(settings.checkpoints_dir, "_video_frames")
    n_real = _extract_frames(real_path, os.path.join(frames_root, "real"))
    n_fake = _extract_frames(fake_path, os.path.join(frames_root, "fake"))
    if n_real == 0 or n_fake == 0:
        return {"status": "failed", "error": "Could not extract frames from both classes."}

    # Reuse the image training routine on the extracted frames.
    from ml.image.train import train_image_model
    result = train_image_model(
        real_path=os.path.join(frames_root, "real"),
        fake_path=os.path.join(frames_root, "fake"),
        validation_split=validation_split, epochs=epochs,
        progress_cb=progress_cb, abort_event=abort_event)
    if result.get("status") == "completed":
        # Re-register the produced model under the 'video' modality too.
        import shutil
        version = checkpoints.new_version("video")
        src = checkpoints.checkpoint_path("image", result["version"])
        dst = checkpoints.checkpoint_path("video", version)
        if os.path.exists(src):
            shutil.copy(src, dst)
            checkpoints.register("video", version, dst,
                                 accuracy=result.get("accuracy"),
                                 is_stable=True, activate=True,
                                 details={"frames_real": n_real, "frames_fake": n_fake})
            result["video_version"] = version
    return result


if __name__ == "__main__":
    print(train_video_model())

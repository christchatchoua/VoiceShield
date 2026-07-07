"""Audio feature extraction (MFCC + spectral + chroma), upgraded from the
legacy Vshield.py logic."""
import numpy as np
import librosa
from config import settings


def extract_features(audio_path: str, sr: int = None):
    """Return a fixed-length feature vector, or None if the file can't be read."""
    if sr is None:
        sr = settings.sample_rate
    try:
        y, _ = librosa.load(audio_path, sr=sr, mono=True)
    except Exception as e:  # corrupt / unreadable file -> caller flags it
        print(f"[audio.features] could not load {audio_path}: {e}")
        return None
    if y is None or len(y) < sr // 10:  # too short to be meaningful
        return None

    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=settings.n_mfcc,
                                n_fft=settings.n_fft, hop_length=settings.hop_length)
    spec = librosa.amplitude_to_db(
        np.abs(librosa.stft(y, n_fft=settings.n_fft, hop_length=settings.hop_length)),
        ref=np.max,
    )
    chroma = librosa.feature.chroma_stft(y=y, sr=sr, n_fft=settings.n_fft,
                                         hop_length=settings.hop_length)
    zcr = librosa.feature.zero_crossing_rate(y)[0]

    feats = np.concatenate([
        mfcc.mean(axis=1), mfcc.std(axis=1),
        spec.mean(axis=1), spec.std(axis=1),
        chroma.mean(axis=1), chroma.std(axis=1),
        [zcr.mean(), zcr.std()],
    ])
    return feats.astype(np.float32)


def get_metadata(audio_path: str) -> dict:
    try:
        y, sr = librosa.load(audio_path, sr=None, mono=False)
        duration = librosa.get_duration(y=y, sr=sr)
        return {
            "sample_rate": int(sr),
            "duration_seconds": round(float(duration), 3),
            "channels": int(y.ndim),
        }
    except Exception as e:
        return {"error": str(e)}

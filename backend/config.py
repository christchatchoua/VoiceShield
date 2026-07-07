"""Central configuration for VoiceShield Enterprise."""
from pydantic_settings import BaseSettings
import os


class Settings(BaseSettings):
    # Database
    database_url: str = "sqlite:///./voiceshield.db"

    # API
    api_title: str = "VoiceShield Enterprise API"
    api_version: str = "1.1.0"
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # Paths
    models_dir: str = "./models"
    checkpoints_dir: str = "./checkpoints"
    audio_model_path: str = "./models/audio_model.pkl"
    image_model_path: str = "./models/image_model.pt"
    video_model_path: str = "./models/video_model.pt"
    text_model_name: str = "gpt2"

    # Datasets
    audio_real_path: str = "./data/audio/real"
    audio_fake_path: str = "./data/audio/fake"
    image_real_path: str = "./data/image/real"
    image_fake_path: str = "./data/image/fake"
    video_real_path: str = "./data/video/real"
    video_fake_path: str = "./data/video/fake"

    # Feature extraction
    sample_rate: int = 16000
    n_mfcc: int = 13
    n_fft: int = 2048
    hop_length: int = 512

    # Decision thresholds (confidence below this margin -> UNCERTAIN)
    uncertain_margin: float = 0.10

    # Security
    secret_key: str = "change-this-to-a-secure-random-string-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480
    # Demo admin credentials (override via .env in production)
    admin_username: str = "admin"
    admin_password: str = "voiceshield"

    # Upload limits (bytes)
    max_upload_bytes: int = 100 * 1024 * 1024  # 100 MB

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()

for _d in (settings.models_dir, settings.checkpoints_dir, "./logs"):
    os.makedirs(_d, exist_ok=True)

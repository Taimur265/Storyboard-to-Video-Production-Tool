"""Application configuration settings"""
from typing import List, Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # Application
    APP_NAME: str = "AI Pre-visualization Platform"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    SECRET_KEY: str = "your-secret-key-change-in-production"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8000"]

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/previz"
    REDIS_URL: str = "redis://localhost:6379/0"

    # AI Services
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    VEO_API_KEY: Optional[str] = None
    VEO_API_ENDPOINT: str = "https://api.veo.ai/v1"

    # Storage
    UPLOAD_DIR: str = "./uploads"
    OUTPUT_DIR: str = "./outputs"
    MAX_UPLOAD_SIZE: int = 500 * 1024 * 1024  # 500MB

    # Video Generation
    DEFAULT_VIDEO_WIDTH: int = 1920
    DEFAULT_VIDEO_HEIGHT: int = 1080
    DEFAULT_FPS: int = 24
    DEFAULT_VIDEO_FORMAT: str = "mp4"

    # Audio Generation
    DEFAULT_AUDIO_SAMPLE_RATE: int = 44100
    DEFAULT_AUDIO_FORMAT: str = "wav"

    # Processing
    MAX_CONCURRENT_GENERATIONS: int = 5
    GENERATION_TIMEOUT: int = 300  # seconds

    # Authentication
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ALGORITHM: str = "HS256"

    # Subscription tiers
    TIER_FREE_SHOTS_PER_MONTH: int = 10
    TIER_INDIVIDUAL_SHOTS_PER_MONTH: int = 100
    TIER_PROFESSIONAL_SHOTS_PER_MONTH: int = 500
    TIER_ENTERPRISE_SHOTS_PER_MONTH: int = -1  # Unlimited

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


settings = get_settings()

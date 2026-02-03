"""
Application configuration management.
Uses pydantic-settings for environment variable validation.
"""
from pydantic_settings import BaseSettings
from functools import lru_cache
import os
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Project Settings
    PROJECT_NAME: str = os.getenv("PROJECT_NAME", "faquan-admin")
    DEBUG: bool = os.getenv("DEBUG", "True").lower() == "true"
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./sql_app.db")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "secret")

    # Coze Configuration
    COZE_API_TOKEN: str = os.getenv("COZE_API_TOKEN", "")
    COZE_WORKFLOW_ID: str = os.getenv("COZE_WORKFLOW_ID", "")
    COZE_API_BASE: str = os.getenv("COZE_API_BASE", "https://api.coze.cn/v1")

    # Banana API Configuration
    BANANA_API_KEY: str = os.getenv("BANANA_API_KEY", "")
    BANANA_HOST: str = os.getenv("BANANA_HOST", "https://grsai.dakka.com.cn")
    BANANA_DEFAULT_MODEL: str = os.getenv("BANANA_DEFAULT_MODEL", "nano-banana-pro")
    BANANA_DEFAULT_IMAGE_SIZE: str = os.getenv("BANANA_DEFAULT_IMAGE_SIZE", "4K")
    BANANA_DEFAULT_ASPECT_RATIO: str = os.getenv("BANANA_DEFAULT_ASPECT_RATIO", "9:16")
    BANANA_POLL_INTERVAL: float = float(os.getenv("BANANA_POLL_INTERVAL", "2.0"))
    BANANA_MAX_POLL_ATTEMPTS: int = int(os.getenv("BANANA_MAX_POLL_ATTEMPTS", "300"))
    BANANA_REQUEST_TIMEOUT: int = int(os.getenv("BANANA_REQUEST_TIMEOUT", "300"))

    # Upload Settings
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "../uploads")
    MAX_UPLOAD_SIZE: int = int(os.getenv("MAX_UPLOAD_SIZE", str(10 * 1024 * 1024)))  # 10MB

    class Config:
        case_sensitive = True


@lru_cache()
def get_settings():
    """Get cached settings instance."""
    return Settings()


settings = get_settings()

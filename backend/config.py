"""
Configuration settings for PDF Insights Platform
"""

from pydantic_settings import BaseSettings
from typing import List
import os

class Settings(BaseSettings):
    # Application settings
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"
    SECRET_KEY: str = "your-secret-key-change-in-production"
    
    # Database settings
    DATABASE_URL: str = "postgresql://user:password@localhost:5432/pdf_insights"
    REDIS_URL: str = "redis://localhost:6379"
    
    # CORS settings
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:3001"]
    
    # File upload settings
    UPLOAD_DIR: str = "./uploads"
    MAX_FILE_SIZE: int = 50 * 1024 * 1024  # 50MB
    
    # LLM settings
    LLM_PROVIDER: str = "gemini"  # gemini, openai, azure
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"
    AZURE_OPENAI_KEY: str = ""
    AZURE_OPENAI_BASE: str = ""
    AZURE_OPENAI_VERSION: str = ""
    AZURE_DEPLOYMENT_NAME: str = ""
    
    # TTS settings
    TTS_PROVIDER: str = "azure"  # azure, google, local
    AZURE_TTS_KEY: str = ""
    AZURE_TTS_ENDPOINT: str = ""
    AZURE_TTS_REGION: str = "eastus"
    
    # Adobe PDF settings
    ADOBE_CLIENT_ID: str = ""
    
    # AI/ML settings
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    VECTOR_DIMENSION: int = 384
    MAX_SECTIONS_PER_QUERY: int = 10
    CPU_TIMEOUT_SECONDS: int = 10
    
    # JWT settings
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440  # 24 hours
    
    # API settings
    API_PREFIX: str = "/api/v1"
    FRONTEND_URL: str = "http://localhost:3000"
    BACKEND_URL: str = "http://localhost:8000"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

# Create settings instance
settings = Settings()

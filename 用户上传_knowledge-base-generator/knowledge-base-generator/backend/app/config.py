from pydantic_settings import BaseSettings
from pathlib import Path
import os


class Settings(BaseSettings):
    # 应用配置
    APP_NAME: str = "Knowledge Base Generator"
    DEBUG: bool = True
    
    # 上传配置
    MAX_FILE_SIZE: int = 5 * 1024 * 1024 * 1024  # 5GB
    CHUNK_SIZE: int = 10 * 1024 * 1024  # 10MB chunks
    UPLOAD_DIR: Path = Path("./uploads")
    TEMP_DIR: Path = Path("./temp")
    
    # 数据库配置
    DATABASE_URL: str = "sqlite:///./knowledge_base.db"
    
    # Redis配置
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    
    # Celery配置
    CELERY_BROKER_URL: str = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
    CELERY_RESULT_BACKEND: str = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0")
    
    # 知识库输出配置
    OUTPUT_DIR: Path = Path("./knowledge_base_output")
    
    # CORS配置
    CORS_ORIGINS: list = ["http://localhost:3000", "http://localhost:8080"]
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()

# 确保必要的目录存在
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
settings.TEMP_DIR.mkdir(parents=True, exist_ok=True)
settings.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

from typing import List, Optional, Dict, Any
from functools import lru_cache
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Application
    app_name: str = "VoiceCare API"
    app_version: str = "1.0.0"
    debug: bool = True
    environment: str = "development"
    
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    
    # Database
    database_url: str = "mysql+pymysql://voicecare:voicecare123@51.91.249.6:3306/voicecare_db"
    database_pool_size: int = 20
    database_max_overflow: int = 40
    
    # Security
    secret_key: str = "your-secret-key-change-in-production-min-32-chars"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    
    # CORS - Allow all origins in development
    cors_origins: str = "*"
    
    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",")]
    
    # File Upload
    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 10
    allowed_audio_types: str = "audio/mpeg,audio/mp3,audio/wav,audio/aac,audio/m4a"
    max_voice_duration_seconds: int = 180
    
    @property
    def allowed_audio_types_list(self) -> List[str]:
        return [mime.strip() for mime in self.allowed_audio_types.split(",")]
    
    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024
    
    # Alarm Settings
    default_acknowledgment_window_minutes: int = 30
    max_instances_generate_days: int = 90
    
    # Logging
    log_level: str = "INFO"
    log_file: str = "logs/app.log"
    
    # Firebase Cloud Messaging
    firebase_credentials_path: Optional[str] = None
    fcm_server_key: Optional[str] = None
    
    class Config:
        env_file = ".env"
        case_sensitive = False

@lru_cache()
def get_settings() -> Settings:
    """Cached settings instance"""
    return Settings()

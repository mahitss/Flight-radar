import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # App Settings
    PROJECT_NAME: str = "Aviation Intelligence Platform"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    ENABLE_DEMO_DATA: bool = os.getenv(
        "ENABLE_DEMO_DATA", "true" if ENVIRONMENT == "development" else "false"
    ).lower() == "true"
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "")
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "http://localhost:3000")
    API_VERSION: str = os.getenv("API_VERSION", "0.1.0")
    
    # TimescaleDB / PostgreSQL
    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/aviation_db")
    FALLBACK_DATABASE_URL: str = os.getenv("FALLBACK_DATABASE_URL", "sqlite:///./aviation_sqlite.db")
    
    # Redis
    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", 6379))
    
    # Kafka / Redpanda
    KAFKA_BOOTSTRAP_SERVERS: str = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:19092")
    
    # Elasticsearch
    ELASTICSEARCH_URL: str = os.getenv("ELASTICSEARCH_URL", "http://localhost:9200")
    
    # AI models & settings
    AI_ASSISTANT_MODEL: str = os.getenv("AI_ASSISTANT_MODEL", "rule-based-nlp")

    model_config = SettingsConfigDict(case_sensitive=True, extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

settings = Settings()

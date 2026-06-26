import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # App Settings
    PROJECT_NAME: str = "Aviation Intelligence Platform"
    API_V1_STR: str = "/api/v1"
    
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

    class Config:
        case_sensitive = True

settings = Settings()

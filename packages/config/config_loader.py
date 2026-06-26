import os
import yaml
import logging

logger = logging.getLogger(__name__)

class Configuration:
    """Loads hierarchical settings from YAML configuration files with environment overrides."""
    
    def __init__(self):
        self.env = os.getenv("APP_ENV", "development").lower()
        self.config_dir = os.path.dirname(os.path.abspath(__file__))
        self.settings = {}
        
        # 1. Load default/base configuration
        self._load_yaml("development.yaml")
        
        # 2. Overwrite with environment-specific configuration
        if self.env != "development":
            self._load_yaml(f"{self.env}.yaml")
            
        logger.info(f"Loaded configuration for environment: {self.env.upper()}")

    def _load_yaml(self, filename: str):
        path = os.path.join(self.config_dir, filename)
        if os.path.exists(path):
            try:
                with open(path, "r") as f:
                    data = yaml.safe_load(f)
                    if data:
                        self.settings.update(data)
            except Exception as e:
                logger.error(f"Failed to load YAML config from {path}: {e}")

    def get(self, key: str, default: any = None) -> any:
        """Retrieves a configuration key, prioritizing environment variables overrides."""
        # Convert key to uppercase for env matching (e.g., database_url -> DATABASE_URL)
        env_key = key.upper()
        env_val = os.getenv(env_key)
        if env_val is not None:
            # Handle standard casting
            if env_val.isdigit():
                return int(env_val)
            if env_val.lower() in ["true", "yes", "on"]:
                return True
            if env_val.lower() in ["false", "no", "off"]:
                return False
            return env_val
            
        return self.settings.get(key, default)

    @property
    def DATABASE_URL(self) -> str:
        return self.get("database_url", "postgresql://postgres:postgres@localhost:5432/aviation_db")

    @property
    def FALLBACK_DATABASE_URL(self) -> str:
        return self.get("fallback_database_url", "sqlite:///./aviation_sqlite.db")

    @property
    def REDIS_HOST(self) -> str:
        return self.get("redis_host", "localhost")

    @property
    def REDIS_PORT(self) -> int:
        return int(self.get("redis_port", 6379))

    @property
    def KAFKA_BOOTSTRAP_SERVERS(self) -> str:
        return self.get("kafka_bootstrap_servers", "localhost:19092")

    @property
    def ELASTICSEARCH_URL(self) -> str:
        return self.get("elasticsearch_url", "http://localhost:9200")

    @property
    def AI_ASSISTANT_MODEL(self) -> str:
        return self.get("ai_assistant_model", "rule-based-nlp")

    @property
    def PROJECT_NAME(self) -> str:
        return self.get("project_name", "SkylineIQ Aviation Platform")

    @property
    def API_V1_STR(self) -> str:
        return self.get("api_v1_str", "/api/v1")

# Global settings instance
settings = Configuration()

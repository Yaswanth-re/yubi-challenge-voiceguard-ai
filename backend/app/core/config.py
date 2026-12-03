from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    PROJECT_NAME: str = "VoiceGuard AI"
    VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = False

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://voiceguard:voiceguard_secret@localhost:5432/voiceguard"
    DATABASE_SYNC_URL: str = "postgresql+psycopg2://voiceguard:voiceguard_secret@localhost:5432/voiceguard"
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_TOPIC_EVENTS: str = "voiceguard.conversation.events"
    KAFKA_TOPIC_DLQ: str = "voiceguard.conversation.dlq"
    KAFKA_CONSUMER_GROUP: str = "voiceguard-workers"

    # Auth
    SECRET_KEY: str = "change-me-in-production-use-a-real-secret-key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    # Rate limiting
    RATE_LIMIT_PER_MINUTE: int = 300
    BATCH_SIZE_LIMIT: int = 1000

    # LLM providers (optional)
    ANTHROPIC_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    LLM_PROVIDER: str = "none"
    LLM_TIMEOUT: int = 30

    # Risk scoring weights
    RISK_WEIGHT_SEVERITY: float = 0.35
    RISK_WEIGHT_POLICY: float = 0.25
    RISK_WEIGHT_CONFIDENCE: float = 0.20
    RISK_WEIGHT_EVIDENCE: float = 0.20

    # Monitoring
    ENABLE_METRICS: bool = True
    LOG_LEVEL: str = "INFO"

    model_config = {"env_file": ".env", "case_sensitive": True}


settings = Settings()

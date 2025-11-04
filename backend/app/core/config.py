from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import Union


class Settings(BaseSettings):
    app_name: str = "Pain Telehealth API"
    app_version: str = "2.0.0"
    environment: str = "development"
    debug: bool = True

    # Database
    database_url: str

    # PostgreSQL Vector Database
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "postgres"
    postgres_password: str = ""
    postgres_db: str = "pain_telehealth_vectors"

    openai_api_key: str
    openai_model: str = "gpt-4o-mini"
    openai_embed_model: str = "text-embedding-3-small"
    openai_temperature: float = 0.7
    openai_max_tokens: int = 500

    resend_api_key: str
    resend_from_email: str = "Pain Telehealth <noreply@yourdomain.com>"

    otp_expiry_minutes: int = 10
    otp_length: int = 6
    otp_max_attempts: int = 3

    vector_dimension: int = 1536
    vector_collection_name: str = "clinical_knowledge"

    chunk_size: int = 500
    chunk_overlap: int = 50

    max_conversation_history: int = 10
    response_language: str = "pt"

    enable_safety_filter: bool = True
    enable_ethical_disclaimer: bool = True

    cors_origins: Union[list[str], str] = [
        "http://localhost:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3000",
    ]

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()

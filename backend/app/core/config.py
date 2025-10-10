from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False)

    # App settings
    app_name: str = Field(default="Pain Telehealth AI Backend", alias="APP_NAME")
    app_env: str = Field(default="dev", alias="APP_ENV")
    app_port: int = Field(default=8000, alias="APP_PORT")

    # CORS settings
    cors_allowed_origins: str = Field(default="http://localhost:3000", alias="CORS_ALLOWED_ORIGINS")

    # Database settings
    db_host: str = Field(default="localhost", alias="DB_HOST")
    db_port: int = Field(default=5432, alias="DB_PORT")
    db_name: str = Field(default="telehealth_ai", alias="DB_NAME")
    db_user: str = Field(default="postgres", alias="DB_USER")
    db_pass: str = Field(default="1234", alias="DB_PASS")
    vector_dim: int = Field(default=1024, alias="VECTOR_DIM")

    # AI/LLM settings
    google_api_key: str = Field(default="", alias="GOOGLE_API_KEY")
    gemini_model: str = Field(default="gemini-1.5-flash", alias="GEMINI_MODEL")
    gemini_embed_model: str = Field(default="text-embedding-004", alias="GEMINI_EMBED_MODEL")

    # Processing settings
    chunk_size: int = Field(default=1200, alias="CHUNK_SIZE")
    chunk_overlap: int = Field(default=200, alias="CHUNK_OVERLAP")

    # Auth settings
    auth_demo_user: str = Field(default="admin", alias="AUTH_DEMO_USER")
    auth_demo_pass: str = Field(default="changeme", alias="AUTH_DEMO_PASS")
    jwt_secret: str = Field(default="supersecretjwt", alias="JWT_SECRET")
    jwt_expire_minutes: int = Field(default=60, alias="JWT_EXPIRE_MINUTES")

    # Content filtering
    negative_keywords: str = Field(default="", alias="NEGATIVE_KEYWORDS")
    disclaimer: str = Field(default="The information above is educational and does not replace medical evaluation.", alias="DISCLAIMER")

    @property
    def negative_keywords_list(self):
        return [w.strip().lower() for w in self.negative_keywords.split(',') if w.strip()]

    @property
    def database_url(self) -> str:
        return f"postgresql+psycopg2://{self.db_user}:{self.db_pass}@{self.db_host}:{self.db_port}/{self.db_name}"

settings = Settings()

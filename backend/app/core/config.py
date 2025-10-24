"""
Pain Telehealth - Clean Configuration
OpenAI + Supabase/PostgreSQL + LangChain
"""
from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import Optional, Union


class Settings(BaseSettings):
    """Application settings - all from environment variables"""
    
    # ========== Application ==========
    app_name: str = "Pain Telehealth"
    app_version: str = "2.0.0"
    environment: str = "development"
    debug: bool = True
    
    # ========== Database (Supabase PostgreSQL) ==========
    database_url: str
    # Supabase connection string format:
    # postgresql://postgres:[password]@[project-ref].supabase.co:5432/postgres
    # Get from: https://app.supabase.com/project/_/settings/database
    
    # ========== Supabase (Required for Auth) ==========
    supabase_url: str  # https://[project-ref].supabase.co
    supabase_key: str  # anon key for client-side, service_role for server-side
    supabase_service_role_key: Optional[str] = None  # Service role key for admin operations
    
    # ========== OpenAI ==========
    openai_api_key: str
    openai_model: str = "gpt-4o-mini"  # Chat model
    openai_embed_model: str = "text-embedding-3-small"  # Embeddings
    openai_temperature: float = 0.7
    openai_max_tokens: int = 500  # Keep responses concise
    
    # ========== Vector Store ==========
    vector_dimension: int = 1536  # OpenAI text-embedding-3-small dimension (matches schema)
    vector_collection_name: str = "clinical_knowledge"
    
    # ========== Text Chunking ==========
    chunk_size: int = 500  # Target characters per chunk
    chunk_overlap: int = 50  # Overlap between chunks
    
    # ========== Conversation Settings ==========
    max_conversation_history: int = 10  # Last N messages to remember
    response_language: str = "pt"  # Portuguese by default
    
    # ========== Safety & Ethics ==========
    enable_safety_filter: bool = True
    enable_ethical_disclaimer: bool = True
    
    # ========== CORS ==========
    cors_origins: Union[list[str], str] = [
        "http://localhost:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3000",
    ]
    
    @field_validator('cors_origins', mode='before')
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS origins from comma-separated string or list"""
        if isinstance(v, str):
            # Split by comma and strip whitespace
            return [origin.strip() for origin in v.split(',') if origin.strip()]
        return v
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()


"""Configuration management for Field Operations System."""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Azure OpenAI Configuration
    azure_openai_api_key: str
    azure_openai_endpoint: str
    azure_embedding_deployment: str = "text-embedding-3-large"
    azure_llm_deployment: str = "gpt-5"
    
    # Azure OpenAI API Version
    azure_openai_api_version: str = "2024-08-01-preview"
    
    # Application Settings
    cors_origins: list[str] = ["http://localhost:4200", "http://localhost:3000"]
    sop_data_path: str = "app/data/sops.json"
    
    # Recommendation Settings
    max_sop_matches: int = 5
    recommendation_timeout: int = 90  # Increased for O1-series models
    min_relevance_threshold: float = 0.0
    
    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()

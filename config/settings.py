from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

SearchStrategy = Literal["keyword", "vector", "hybrid"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Typesense
    TYPESENSE_API_KEY: str = Field(min_length=1)
    TYPESENSE_HOST: str = "localhost"
    TYPESENSE_PORT: int = Field(default=8108, ge=1, le=65535)
    TYPESENSE_PROTOCOL: Literal["http", "https"] = "http"
    COLLECTION_NAME: str = "faq_collection_embeddings"

    # Retrieval
    SEARCH_STRATEGY: SearchStrategy = "keyword"
    EMBEDDING_MODEL: str = "jinaai/jina-embeddings-v4"
    EMBEDDING_DIM: int = Field(default=512, ge=128, le=2048)

    # Google Gemini
    GOOGLE_API_KEY: str = Field(min_length=1)
    GEMINI_MODEL: str = "gemini-2.0-flash"

    # API
    API_TITLE: str = "RAG Chatbot - Siloam Hospitals"
    API_DESCRIPTION: str = "Chatbot QnA dengan RAG menggunakan Typesense dan Google Gemini"
    API_VERSION: str = "1.0.0"
    CORS_ORIGINS: list[str] = ["*"]


settings = Settings()

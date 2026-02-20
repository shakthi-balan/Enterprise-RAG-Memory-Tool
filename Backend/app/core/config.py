"""Application Configuration — loads from .env via pydantic-settings."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    APP_NAME: str = "Enterprise AI Memory Tool"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "change-me-to-a-random-secret-key"

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./app.db"

    # Authentication
    JWT_SECRET_KEY: str = "change-me-to-a-random-jwt-secret"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRY_HOURS: int = 24

    # OpenAI
    OPENAI_API_KEY: str = ""
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-large"
    OPENAI_COMPLETION_MODEL: str = "gpt-4o"

    # Vector Store
    VECTOR_STORE_PROVIDER: str = "chroma"  # pinecone | chroma
    PINECONE_API_KEY: str = ""
    PINECONE_INDEX_NAME: str = "enterprise-memory"
    PINECONE_ENVIRONMENT: str = "us-east-1"

    # Chroma (local dev fallback)
    CHROMA_PERSIST_DIR: str = "./chroma_data"

    # Graph Database
    GRAPH_STORE_PROVIDER: str = "neo4j"
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "password"

    # LLM Provider
    LLM_PROVIDER: str = "openai"  # openai | anthropic | ollama

    # Rate Limiting
    RATE_LIMIT_PER_HOUR: int = 20

    # File Upload
    MAX_FILE_SIZE_MB: int = 50
    UPLOAD_DIR: str = "./uploads"
    ALLOWED_FILE_TYPES: str = ".pdf,.docx,.txt,.xlsx,.xls,.pptx"

    # Chunking
    CHUNK_SIZE: int = 1024
    CHUNK_OVERLAP: int = 200

    # Embeddings
    EMBEDDING_BATCH_SIZE: int = 100

    @property
    def max_file_size_bytes(self) -> int:
        return self.MAX_FILE_SIZE_MB * 1024 * 1024

    @property
    def allowed_file_types_list(self) -> list[str]:
        return [ft.strip() for ft in self.ALLOWED_FILE_TYPES.split(",")]

    @property
    def upload_path(self) -> Path:
        path = Path(self.UPLOAD_DIR)
        path.mkdir(parents=True, exist_ok=True)
        return path


settings = Settings()

from pydantic_settings import BaseSettings
from typing import List
import os

class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://user:password@localhost:5432/document_parser"
    postgres_db: str = "document_parser"
    postgres_user: str = "user"
    postgres_password: str = "password"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    
    # OpenAI
    openai_api_key: str = ""
    
    # Security
    secret_key: str = "your-secret-key-here"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # Rate Limiting
    rate_limit_per_minute: int = 60
    
    # File Upload
    max_file_size_mb: int = 50
    allowed_file_types: str = "pdf,docx,doc,txt,png,jpg,jpeg"
    
    # Vector Database
    vector_dimension: int = 1536
    similarity_threshold: float = 0.7
    
    # Chunking
    chunk_size: int = 1000
    chunk_overlap: int = 200
    
    # Redis
    redis_url: str = "redis://localhost:6379"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Override with environment variables if they exist
        if os.getenv("DATABASE_URL"):
            self.database_url = os.getenv("DATABASE_URL")
        if os.getenv("POSTGRES_DB"):
            self.postgres_db = os.getenv("POSTGRES_DB")
        if os.getenv("POSTGRES_USER"):
            self.postgres_user = os.getenv("POSTGRES_USER")
        if os.getenv("POSTGRES_PASSWORD"):
            self.postgres_password = os.getenv("POSTGRES_PASSWORD")
        if os.getenv("POSTGRES_HOST"):
            self.postgres_host = os.getenv("POSTGRES_HOST")
        if os.getenv("POSTGRES_PORT"):
            self.postgres_port = int(os.getenv("POSTGRES_PORT"))
        if os.getenv("OPENAI_API_KEY"):
            self.openai_api_key = os.getenv("OPENAI_API_KEY")
        if os.getenv("SECRET_KEY"):
            self.secret_key = os.getenv("SECRET_KEY")
        if os.getenv("ALGORITHM"):
            self.algorithm = os.getenv("ALGORITHM")
        if os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES"):
            self.access_token_expire_minutes = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES"))
        if os.getenv("RATE_LIMIT_PER_MINUTE"):
            self.rate_limit_per_minute = int(os.getenv("RATE_LIMIT_PER_MINUTE"))
        if os.getenv("MAX_FILE_SIZE_MB"):
            self.max_file_size_mb = int(os.getenv("MAX_FILE_SIZE_MB"))
        if os.getenv("ALLOWED_FILE_TYPES"):
            self.allowed_file_types = os.getenv("ALLOWED_FILE_TYPES")
        if os.getenv("VECTOR_DIMENSION"):
            self.vector_dimension = int(os.getenv("VECTOR_DIMENSION"))
        if os.getenv("SIMILARITY_THRESHOLD"):
            self.similarity_threshold = float(os.getenv("SIMILARITY_THRESHOLD"))
    
    @property
    def allowed_file_types_list(self) -> List[str]:
        """Get allowed file types as a list"""
        return self.allowed_file_types.split(",")

settings = Settings()

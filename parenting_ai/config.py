from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os

from dotenv import load_dotenv


load_dotenv()


@dataclass(slots=True)
class AppConfig:
    app_name: str
    environment: str
    secret_key: str
    groq_api_key: str | None
    groq_model: str
    embedding_model: str
    document_path: Path
    sqlite_path: Path
    db_provider: str
    mysql_host: str
    mysql_port: int
    mysql_user: str
    mysql_password: str
    mysql_database: str
    vector_store_provider: str
    top_k: int
    jwt_expiry_minutes: int
    enable_llm_calls: bool

    @classmethod
    def from_env(cls) -> "AppConfig":
        root = Path(__file__).resolve().parent.parent
        default_document_path = root / "data" / "parenting_docs.txt"
        document_path = Path(os.getenv("DOCUMENT_PATH", str(default_document_path)))
        if not document_path.is_absolute():
            document_path = root / document_path
        return cls(
            app_name=os.getenv("APP_NAME", "Parenting AI Assistant"),
            environment=os.getenv("APP_ENV", "development"),
            secret_key=os.getenv("APP_SECRET_KEY", "change-me"),
            groq_api_key=os.getenv("GROQ_API_KEY"),
            groq_model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            embedding_model=os.getenv(
                "EMBEDDING_MODEL",
                "sentence-transformers/all-MiniLM-L6-v2",
            ),
            document_path=document_path,
            sqlite_path=root / "data" / "parenting_ai.db",
            db_provider=os.getenv("DB_PROVIDER", "sqlite").lower(),
            mysql_host=os.getenv("MYSQL_HOST", "localhost"),
            mysql_port=int(os.getenv("MYSQL_PORT", "3306")),
            mysql_user=os.getenv("MYSQL_USER", "root"),
            mysql_password=os.getenv("MYSQL_PASSWORD", "1234"),
            mysql_database=os.getenv("MYSQL_DATABASE", "parenting_ai"),
            vector_store_provider=os.getenv("VECTOR_STORE_PROVIDER", "faiss"),
            top_k=int(os.getenv("TOP_K", "4")),
            jwt_expiry_minutes=int(os.getenv("JWT_EXPIRY_MINUTES", "120")),
            enable_llm_calls=os.getenv("ENABLE_LLM_CALLS", "false").lower() == "true",
        )
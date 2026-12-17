import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Read settings from the .env file in the project root (real environment variables win).
load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def _normalise_db_url(url: str) -> str:
    """Our Postgres driver is psycopg 3, so plain postgresql:// URLs need the +psycopg suffix."""
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


@dataclass(frozen=True)
class Settings:
    database_url: str = _normalise_db_url(os.getenv("DATABASE_URL", "sqlite:///./dev.db"))
    secret_key: str = os.getenv("SECRET_KEY", "dev-secret-change-me-dev-secret-0123456789")
    token_minutes: int = int(os.getenv("TOKEN_MINUTES", "1440"))
    cors_origins: tuple = tuple(
        os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    )


settings = Settings()
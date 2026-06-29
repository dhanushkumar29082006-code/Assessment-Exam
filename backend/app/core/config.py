import os
from dotenv import load_dotenv
from typing import List

load_dotenv()


def normalize_database_url(url: str) -> str:
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


class Settings:
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_KEY: str = os.getenv("SUPABASE_KEY", "")
    DATABASE_URL: str = normalize_database_url(os.getenv("DATABASE_URL", ""))
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    SUPABASE_STORAGE_BUCKET: str = os.getenv("SUPABASE_STORAGE_BUCKET", "documents")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "change-me")
    CORS_ORIGINS: List[str] = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",") if origin.strip()]

    def validation_warnings(self) -> list[str]:
        warnings = []
        if not self.DATABASE_URL or "user:password@db.host" in self.DATABASE_URL:
            warnings.append("DATABASE_URL is missing or still points to the placeholder host; database writes will use demo fallback when possible.")
        if not self.OPENAI_API_KEY or self.OPENAI_API_KEY.startswith("sk-..."):
            warnings.append("OPENAI_API_KEY is missing or placeholder; AI generation will use the local validated fallback generator.")
        if not self.SUPABASE_URL:
            warnings.append("SUPABASE_URL is missing; Supabase auth/storage integrations will be unavailable.")
        if not self.SUPABASE_KEY:
            warnings.append("SUPABASE_KEY is missing; Supabase server operations will be unavailable.")
        return warnings

    @property
    def demo_mode(self) -> bool:
        return bool(self.validation_warnings())


settings = Settings()

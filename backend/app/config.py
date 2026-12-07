from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Virtuelle KI-Firma"
    api_prefix: str = "/api"
    data_dir: Path = Path(__file__).resolve().parent.parent / "data"
    database_url: str = ""
    encryption_key: str = "dev-only-change-me-in-production-32b!"
    max_parallel_requests: int = 2
    max_job_attempts: int = 3
    daily_token_limit: int = 500_000
    daily_cost_limit_usd: float = 50.0
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
    ]
    auth_token: str = ""
    server_mode: bool = False
    # Optional PostgreSQL: DATABASE_URL=postgresql+psycopg://user:pass@host/db
    backup_retention_count: int = 14
    backup_target_dir: str = ""

    def resolved_database_url(self) -> str:
        if self.database_url:
            return self.database_url
        self.data_dir.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{self.data_dir / 'firma.db'}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
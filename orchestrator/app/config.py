"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Postgres DSN — e.g. postgresql://user:pass@localhost:5432/nexductor
    database_url: str = "postgresql://postgres:postgres@localhost:5432/nexductor"

    # Services targeted by the test pipeline (comma-separated names)
    pipeline_services: str = "orchestrator,dashboard,runner,spec-runner"

    # Base URL this orchestrator is reachable at (used by reporter.py callbacks)
    orchestrator_base_url: str = "http://localhost:8000"

    # Execution timeout per service (seconds)
    service_timeout_seconds: int = 300

    # DB retry settings
    db_retry_attempts: int = 3
    db_retry_delay_seconds: float = 1.0

    @property
    def service_list(self) -> list[str]:
        return [s.strip() for s in self.pipeline_services.split(",") if s.strip()]


settings = Settings()

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent.parent
DATA_DIR = BACKEND_DIR / "data"
LOG_DIR = BACKEND_DIR / "logs"


class Settings(BaseSettings):
    app_name: str = "闲鱼 AI 智能运营助手"
    app_env: str = "development"
    api_prefix: str = "/api"
    debug: bool = True
    database_url: str = f"sqlite:///{(DATA_DIR / 'app.sqlite3').as_posix()}"
    log_level: str = "INFO"
    ai_provider: str = "mock"
    qwen_api_base: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    qwen_api_key: str = ""
    qwen_model: str = "qwen-plus"
    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    frontend_api_base_url: str = "http://127.0.0.1:8000"
    default_account: str = "mock-device-01"
    automation_mode: str = "mock"

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]

    model_config = SettingsConfigDict(
        env_file=(
            PROJECT_DIR / ".env",
            BACKEND_DIR / ".env",
            BACKEND_DIR / ".env.local",
        ),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
DATA_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

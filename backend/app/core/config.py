from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Required: no default, so the app refuses to start if they're missing
    DATABASE_URL: str
    REDIS_URL: str
    SECRET_KEY: str = Field(min_length=32)
    DISCORD_WEBHOOK_URL: str = ""

    MAX_MONITORS_PER_USER: int = 10
    LOGIN_MAX_PER_USER: int = 5      # failures by IP + email in the window
    LOGIN_MAX_PER_IP: int = 20       # failures by IP in the window
    LOGIN_WINDOW_SECONDS: int = 900  # 15 min
    
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    # Comma-separated in .env, e.g. http://localhost:5173,https://example.com
    CORS_ORIGINS: str = ""

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    # In Docker the values come from the container environment. The env_file is only
    # a convenience for running the backend from backend/ on your host (root .env).
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")


settings = Settings()
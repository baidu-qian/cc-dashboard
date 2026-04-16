from pydantic import model_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "CC-Dashboard"
    debug: bool = False
    database_url: str = ""
    redis_url: str = "redis://localhost:6379/0"
    anthropic_api_key: str = ""

    @model_validator(mode="after")
    def _check_database_url(self) -> "Settings":
        if not self.database_url:
            raise ValueError(
                "database_url must be set via environment variable or .env file"
            )
        return self

    class Config:
        env_file = ".env"


settings = Settings()

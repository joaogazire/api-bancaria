from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Sem valor padrão de propósito: a aplicação não sobe sem uma chave própria.
    secret_key: str = Field(min_length=32)
    database_url: str = "sqlite+aiosqlite:///./bank.db"
    access_token_minutes: int = 30


settings = Settings()

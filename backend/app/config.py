from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./traceqa.db"
    allowed_origin: str = "http://localhost:5194"
    cookie_secure: bool = False
    session_hours: int = 8
    max_upload_bytes: int = 2_000_000
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")


settings = Settings()

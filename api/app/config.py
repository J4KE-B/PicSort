from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    google_client_id: str
    google_client_secret: str
    google_redirect_uri: str = "http://localhost:8000/auth/google/callback"
    google_oauth_scopes: str = "https://www.googleapis.com/auth/drive.readonly https://www.googleapis.com/auth/drive.file openid email profile"

    session_cookie_name: str = "picsort_session"
    session_secret_key: str
    session_ttl_hours: int = 168
    session_cookie_secure: bool = False

    token_encryption_key: str

    postgres_db: str = "picsort"
    postgres_user: str = "picsort"
    postgres_password: str = "picsort"
    postgres_host: str = "postgres"
    postgres_port: int = 5432

    redis_host: str = "redis"
    redis_port: int = 6379

    web_origin: str = "http://localhost:3000"
    api_origin: str = "http://localhost:8000"

    data_dir: str = "/app/data"

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def redis_url(self) -> str:
        return f"redis://{self.redis_host}:{self.redis_port}/0"


settings = Settings()

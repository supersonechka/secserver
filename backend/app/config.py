from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    database_url: str = "postgresql://physsec:physsec@localhost:5432/physsec"
    jwt_secret: str = "change-me-in-production-use-long-random-string"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    seed_demo_data: bool = True
    seed_initial_objects: bool = True
    admin_username: str = ""
    admin_password: str = ""
    admin_email: str = ""
    api_workers: int = 1
    email_verification_expire_minutes: int = 15
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_from_name: str = "ФизБезопасность"
    smtp_use_tls: bool = True
    smtp_use_ssl: bool = False


settings = Settings()

from pydantic_settings import BaseSettings, SettingsConfigDict
import os


def _require_secret(var_name: str) -> str:
    """Return a required secret from the environment, or fail fast.

    No built-in default is provided: the app must not run with a signing key
    that is public in the source tree.
    """
    value = os.getenv(var_name)
    if not value:
        raise RuntimeError(
            f"{var_name} is not set. Generate a strong value with "
            f"`openssl rand -hex 32` and set it in your .env file."
        )
    return value


class Settings(BaseSettings):
    SECRET_KEY: str = _require_secret("AUTH_SECRET_KEY")
    REFRESH_SECRET_KEY: str = _require_secret("AUTH_REFRESH_SECRET_KEY")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 512
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database settings
    DB_HOST: str = os.getenv("DB_HOST", "localhost")
    DB_PORT: int = int(os.getenv("DB_PORT", "3306"))
    DB_USER: str = os.getenv("DB_USER", "root")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "")
    DB_NAME: str = os.getenv("DB_NAME", "aievaluation")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

settings = Settings()
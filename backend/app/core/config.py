from functools import lru_cache
from typing import Literal

from pydantic import Field, PostgresDsn, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

#: Shipped defaults. Fine on a laptop, dangerous anywhere else - see
#: `_refuse_insecure_defaults`.
_DEFAULT_JWT_SECRET = "change-me-in-production"
_DEFAULT_ADMIN_PASSWORD = "changeme123"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    ENV: Literal["local", "staging", "production"] = "local"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"
    PROJECT_NAME: str = "Seva Hospital API"

    # --- Database -------------------------------------------------------
    DATABASE_URL: PostgresDsn = Field(
        default="postgresql+asyncpg://seva:seva@localhost:5432/seva",
        description="Must use the asyncpg driver. Sync drivers will deadlock the event loop.",
    )
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_ECHO: bool = False

    # --- Auth -----------------------------------------------------------
    JWT_SECRET: str = _DEFAULT_JWT_SECRET
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 12
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # --- Cloudflare R2 (S3 compatible) ----------------------------------
    R2_ACCOUNT_ID: str = ""
    R2_ACCESS_KEY_ID: str = ""
    R2_SECRET_ACCESS_KEY: str = ""
    R2_BUCKET: str = "seva-dev"
    R2_REGION: str = "auto"
    R2_ENDPOINT: str = ""  # derived from account id when blank
    R2_PUBLIC_BASE_URL: str = ""  # optional CDN domain in front of the bucket

    PRESIGN_UPLOAD_EXPIRY_SECONDS: int = 60 * 15
    PRESIGN_VIEW_EXPIRY_SECONDS: int = 60 * 10
    MULTIPART_THRESHOLD_BYTES: int = 50 * 1024 * 1024  # videos above this go multipart
    MAX_UPLOAD_BYTES: int = 2 * 1024 * 1024 * 1024

    # --- CORS -----------------------------------------------------------
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    # --- Observability ---------------------------------------------------
    SENTRY_DSN: str = ""

    # --- Bootstrap -------------------------------------------------------
    FIRST_ADMIN_EMAIL: str = "admin@sevahospital.in"
    FIRST_ADMIN_PASSWORD: str = _DEFAULT_ADMIN_PASSWORD

    @model_validator(mode="after")
    def _refuse_insecure_defaults(self) -> "Settings":
        """Outside local dev, refuse to boot with secrets everyone can read on GitHub.

        A forgotten JWT_SECRET lets anyone mint an admin token; a forgotten admin
        password is the README's own example login. Failing at startup is far
        cheaper than discovering either in an audit log.
        """
        if self.ENV == "local":
            return self
        problems = []
        if self.JWT_SECRET == _DEFAULT_JWT_SECRET or len(self.JWT_SECRET) < 32:
            problems.append(
                "JWT_SECRET must be set to a random value of at least 32 characters "
                '(python -c "import secrets; print(secrets.token_urlsafe(48))")'
            )
        if (
            self.FIRST_ADMIN_PASSWORD == _DEFAULT_ADMIN_PASSWORD
            or len(self.FIRST_ADMIN_PASSWORD) < 12
        ):
            problems.append("FIRST_ADMIN_PASSWORD must be changed and at least 12 characters")
        if problems:
            raise ValueError(f"Refusing to start with ENV={self.ENV}: " + "; ".join(problems))
        return self

    @property
    def r2_endpoint_url(self) -> str:
        if self.R2_ENDPOINT:
            return self.R2_ENDPOINT
        return f"https://{self.R2_ACCOUNT_ID}.r2.cloudflarestorage.com"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

"""Configuration. Every value comes from an environment variable (see .env.example)."""
import os

VALID_VERSIONS = ("V0", "V1", "V2", "V3")


def _int(name: str, default: int) -> int:
    return int(os.getenv(name, str(default)))


class Settings:
    def __init__(self) -> None:
        # FR7: the same code runs as V0, V1, V2 or V3 by changing ONE setting.
        self.rbac_version: str = os.getenv("RBAC_VERSION", "V2").strip().upper()
        if self.rbac_version not in VALID_VERSIONS:
            raise RuntimeError(f"RBAC_VERSION must be one of {VALID_VERSIONS}, got {self.rbac_version!r}")

        self.database_url: str = os.getenv("DATABASE_URL", "postgresql://rbac:rbac@db:5432/rbac")
        self.db_pool_min: int = _int("DB_POOL_MIN", 10)
        self.db_pool_max: int = _int("DB_POOL_MAX", 10)

        self.jwt_secret: str = os.getenv("JWT_SECRET", "")
        if len(self.jwt_secret) < 32:
            raise RuntimeError("JWT_SECRET must be set and at least 32 characters long")
        self.jwt_algorithm: str = "HS256"
        self.jwt_expire_minutes: int = _int("JWT_EXPIRE_MINUTES", 15)  # FR1: default lifetime 15 min

        self.bcrypt_rounds: int = _int("BCRYPT_ROUNDS", 12)
        self.audit_log_path: str = os.getenv("AUDIT_LOG_PATH", "/app/logs/audit.log")


settings = Settings()

from functools import lru_cache
from pathlib import Path
from typing import Annotated
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

BACKEND_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
PRODUCTION_DATABASE_NAME = "rematrix_ai"
DEVELOPMENT_DATABASE_NAME = "rematrix_ai_dev"
TEST_DATABASE_NAME = "rematrix_ai_test"


def validate_database_target(app_env: str, database_name: str) -> None:
    environment = app_env.strip().lower()
    database = database_name.strip()

    if not database:
        raise RuntimeError("A MongoDB database name is required.")

    if environment in {"production", "prod"}:
        if database != PRODUCTION_DATABASE_NAME:
            raise RuntimeError("Production must use the rematrix_ai database.")
        return

    if environment == "test":
        if database != TEST_DATABASE_NAME:
            raise RuntimeError("Tests must use the rematrix_ai_test database.")
        return

    if environment in {"development", "dev"}:
        if database != DEVELOPMENT_DATABASE_NAME:
            raise RuntimeError("Development must use the rematrix_ai_dev database.")
        return

    if database in {PRODUCTION_DATABASE_NAME, TEST_DATABASE_NAME}:
        raise RuntimeError("Unsupported environments cannot use production or test databases.")
    raise RuntimeError("APP_ENV must be development, test, or production.")


class Settings(BaseSettings):
    """Application settings loaded from `.env` and environment variables."""

    model_config = SettingsConfigDict(
        env_file=BACKEND_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = Field(default="ReMatriX AI API")
    APP_VERSION: str = Field(default="0.2.0")
    APP_ENV: str = Field(default="development")
    DEBUG: bool = Field(default=True)
    API_PREFIX: str = Field(default="/api")
    API_V1_PREFIX: str = Field(default="/api/v1")

    # MongoDB Settings
    MONGODB_URI: str = Field(min_length=1)
    DATABASE_NAME: str = Field(default=DEVELOPMENT_DATABASE_NAME)
    MONGODB_TEST_URI: str | None = Field(default=None)
    MONGODB_MIN_POOL_SIZE: int = Field(default=2, ge=0, le=100)
    MONGODB_MAX_POOL_SIZE: int = Field(default=20, ge=1, le=200)
    MONGODB_SERVER_SELECTION_TIMEOUT_MS: int = Field(default=3000, ge=500, le=30000)

    # JWT Security Settings (supports either JWT_SECRET or JWT_SECRET_KEY)
    JWT_SECRET: str | None = Field(default=None)
    JWT_SECRET_KEY: str = Field(
        default="circuitrevive-dev-jwt-secret-change-in-production-env"
    )
    JWT_ALGORITHM: str = Field(default="HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, ge=5, le=1440)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, ge=1, le=90)
    PASSWORD_RESET_TOKEN_EXPIRE_MINUTES: int = Field(default=30, ge=5, le=180)
    ACCOUNT_VERIFICATION_EXPIRE_HOURS: int = Field(default=24, ge=1, le=168)

    # CORS Origins
    BACKEND_CORS_ORIGINS: Annotated[list[str], NoDecode] = Field(
        default=["http://localhost:5173", "http://127.0.0.1:5173"]
    )

    # Upload Storage
    UPLOAD_DIR: Path = Field(default=Path("uploads/pcb_scans"))
    AUTH_DOCUMENTS_DIR: Path = Field(default=Path("uploads/verification_docs"))
    ASSESSMENT_DIR: Path = Field(default=Path("uploads/assessments"))
    MAX_UPLOAD_SIZE_MB: int = Field(default=20, ge=1, le=200)

    # AI Engine Settings
    AI_DEVICE: str = Field(default="auto")
    AI_MODEL_MODE: str = Field(default="auto")
    YOLO_MODEL_PATH: str = Field(default="../ai_engine/weights/pcb_yolo_best.pt")
    PYTORCH_DEFECT_MODEL_PATH: str = Field(default="../ai_engine/weights/defect_resnet18.pth")
    SKLEARN_REUSABILITY_MODEL_PATH: str = Field(default="../ai_engine/weights/reusability_rf.joblib")
    SKLEARN_ASSESSMENT_MODEL_PATH: str = Field(default="../ai_engine/weights/assessment_rf.joblib")
    SKLEARN_VALUATION_MODEL_PATH: str = Field(default="../ai_engine/weights/valuation_regressor.joblib")
    SKLEARN_RECOMMENDATION_RF_PATH: str = Field(default="../ai_engine/weights/recommendation_rf.joblib")
    XGBOOST_RECOMMENDATION_PATH: str = Field(default="../ai_engine/weights/recommendation_xgb.joblib")

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def effective_jwt_secret(self) -> str:
        return (self.JWT_SECRET or self.JWT_SECRET_KEY).strip()


@lru_cache
def get_settings() -> Settings:
    loaded_settings = Settings()
    validate_database_target(loaded_settings.APP_ENV, loaded_settings.DATABASE_NAME)
    return loaded_settings


settings = get_settings()

from app.core.config import Settings, settings

MongoSettings = Settings


def get_db_settings() -> Settings:
    """Return the shared application settings used by the MongoDB client."""
    return settings


db_settings = get_db_settings()

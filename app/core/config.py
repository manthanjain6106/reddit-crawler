from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables.

    Use `APIFY_TOKEN` to authenticate to Apify. Optionally override
    `APIFY_ACTOR` to a different actor id (defaults to `apify/reddit-scraper`).
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    APIFY_TOKEN: str = Field(..., env="APIFY_TOKEN")
    APIFY_ACTOR: str = Field("apify/reddit-scraper", env="APIFY_ACTOR")
    APIFY_REGION: Optional[str] = Field(None, env="APIFY_REGION")
    GOOGLE_API_KEY: str = Field(..., env="GOOGLE_API_KEY")
    MONGODB_URI: str = Field(default="mongodb://localhost:27017", env="MONGODB_URI")
    MONGODB_DB_NAME: str = Field(default="reddit_crawler", env="MONGODB_DB_NAME")


settings = Settings()

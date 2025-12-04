# backend/app/config.py
from pydantic import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    project_name: str = "Fraud Intelligence API"
    environment: str = "dev"
    log_level: str = "INFO"

    # Paths inside the container
    model_path: str = "/app/ml/model.joblib"
    users_path: str = "/app/data/users_data.csv"
    cards_path: str = "/app/data/cards_data.csv"
    mcc_codes_path: str = "/app/data/mcc_codes.json"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

@lru_cache
def get_settings() -> Settings:
    return Settings()

from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Any
from pydantic import (
    AliasChoices,
    AmqpDsn,
    BaseModel,
    Field,
    ImportString,
    PostgresDsn,
    RedisDsn
)
class Settings(BaseSettings):
    POSTGRES_USER: str 
    POSTGRES_PASSWORD: str 
    DATABASE_URL: str 
    RABBITMQ_DEFAULT_USER:str
    RABBITMQ_DEFAULT_PASS:str
    RABBITMQ_URL:str
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8',extra="ignore")


settings=Settings()
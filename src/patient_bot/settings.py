from __future__ import annotations

from pydantic import Field, HttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    openai_api_key: str = Field(alias="OPENAI_API_KEY")
    openai_realtime_model: str = Field(default="gpt-realtime-mini", alias="OPENAI_REALTIME_MODEL")
    twilio_account_sid: str = Field(alias="TWILIO_ACCOUNT_SID")
    twilio_auth_token: str = Field(alias="TWILIO_AUTH_TOKEN")
    twilio_phone_number: str = Field(alias="TWILIO_PHONE_NUMBER")
    public_base_url: HttpUrl = Field(alias="PUBLIC_BASE_URL")
    assessment_number: str = Field(default="+18054398008", alias="ASSESSMENT_NUMBER")
    max_call_seconds: int = Field(default=180, alias="MAX_CALL_SECONDS")

    @field_validator("assessment_number")
    @classmethod
    def require_assessment_number(cls, value: str) -> str:
        if value != "+18054398008":
            raise ValueError("ASSESSMENT_NUMBER must remain +18054398008")
        return value


def get_settings() -> Settings:
    return Settings()

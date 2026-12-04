"""Application settings loaded from environment variables."""

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: Literal["development", "test", "production"] = "development"
    app_name: str = "Rhetora"
    api_prefix: str = "/api/v1"

    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db: str = "rhetora"

    jwt_secret: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    jwt_issuer: str = "rhetora-api"
    jwt_audience: str = "rhetora-web"
    access_token_minutes: int = 15
    refresh_token_days: int = 14

    # NoDecode: the value is a comma-separated string, not JSON, so the
    # validator below does the splitting instead of pydantic-settings.
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173"]
    cookie_secure: bool = False

    anthropic_api_key: str = ""
    ai_model: str = "claude-opus-5-5"
    ai_effort: Literal["low", "medium", "high"] = "medium"

    # TF's AI service (the agentic platform): question scoring goes there first, the
    # way TF does it, then to Claude directly, then to the offline scorer. Both URLs
    # are base URLs without the /api/v1 path; leave them empty to skip the service.
    agent_platform_exam_url: str = ""  # POST /api/v1/exam/evaluate (written answers)
    agent_platform_agents_url: str = ""  # POST /api/v1/agents/run (spoken answers)
    agent_platform_api_key: str = ""
    # TF's generic rubric agent (Placement service): email, passage recall, repeat sentence,
    # fill missing word and error correction, which no TF scorer fits.
    agent_platform_rubric_agent: str = "generic-question-rubric-evaluator"
    agent_platform_timeout_seconds: float = 60.0

    # Rhetora's own agents on the same platform (docs: Rhetora-HR-and-GD-API): the HR
    # interviewer and the group discussion. Base URL without /api/v1; empty means the
    # TF agents URL and key above are used. Unreachable: Claude, then offline.
    rhetora_agents_url: str = ""
    rhetora_agents_api_key: str = ""
    rhetora_hr_agent: str = "rhetora-hr-interview"
    rhetora_gd_agent: str = "rhetora-gd"
    rhetora_agents_timeout_seconds: float = 60.0

    # Server-side speech to text with Whisper, English only (".en" models).
    # Listening questions are text, read aloud by Piper (app/modules/speech/tts.py).
    tts_enabled: bool = True
    tts_voice: str = "models/piper/en_US-lessac-medium.onnx"  # relative to backend/
    listen_link_hours: int = 6  # how long a question's audio link works
    whisper_enabled: bool = True
    whisper_model: str = "base.en"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"

    # Paid plans are parked for now: when False every signed-in user has full
    # access and the plan catalogue is hidden. The subscription code stays in
    # place; set BILLING_ENABLED=true to turn pricing back on.
    billing_enabled: bool = False
    signup_trial_days: int = 0
    bootstrap_admin_email: str = ""
    bootstrap_admin_password: str = ""

    max_failed_logins: int = 5
    lockout_minutes: int = 15

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    def rhetora_agents_base_url(self) -> str:
        return self.rhetora_agents_url or self.agent_platform_agents_url

    def rhetora_agents_key(self) -> str:
        return self.rhetora_agents_api_key or self.agent_platform_api_key

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def ai_enabled(self) -> bool:
        return bool(self.anthropic_api_key)

    @property
    def agent_exam_enabled(self) -> bool:
        return bool(self.agent_platform_exam_url and self.agent_platform_api_key)

    @property
    def agent_run_enabled(self) -> bool:
        return bool(self.agent_platform_agents_url and self.agent_platform_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]

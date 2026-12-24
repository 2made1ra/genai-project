from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

POLZA_BASE_URL = "https://polza.ai/api/v1"
LANGFUSE_CLOUD_URL = "https://cloud.langfuse.com"


class LLMSettings(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, str_strip_whitespace=True, hide_input_in_errors=True
    )

    model: str = Field(min_length=1)
    timeout_seconds: float = Field(gt=0, allow_inf_nan=False)
    max_retries: int = Field(ge=0)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", hide_input_in_errors=True
    )

    llm: LLMSettings
    polza_api_key: SecretStr
    langfuse_public_key: SecretStr | None = None
    langfuse_secret_key: SecretStr | None = None
    langfuse_base_url: str = LANGFUSE_CLOUD_URL

    @field_validator("polza_api_key")
    @classmethod
    def validate_api_key(cls, key: SecretStr) -> SecretStr:
        """Reject empty and whitespace-only Polza API keys."""
        if not key.get_secret_value().strip():
            raise ValueError("Set POLZA_API_KEY in .env or the environment")
        return key


def load_settings() -> Settings:
    """Validate model settings from YAML and load credentials from the environment or .env."""
    with Path("config/config.yaml").open(encoding="utf-8") as stream:
        try:
            config = yaml.safe_load(stream)
        except yaml.YAMLError:
            raise ValueError("Invalid YAML in config/config.yaml") from None
    if not isinstance(config, dict) or config.keys() != {"llm"}:
        raise ValueError("config/config.yaml must contain only the llm section")
    return Settings(llm=LLMSettings.model_validate(config["llm"]))

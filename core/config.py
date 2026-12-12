import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Settings(BaseModel):
    model_config = ConfigDict(extra="ignore")

    llm_provider: Literal["mock", "ollama", "openai"] = "mock"
    llm_base_url: str | None = None
    llm_model: str | None = None
    llm_api_key: str | None = None
    database_path: Path = Path("./nexus.db")
    workspace: Path = Path(".")
    request_timeout: float = Field(default=30.0, gt=0, le=300)

    @classmethod
    def from_env(cls) -> "Settings":
        values: dict[str, object] = {}
        env_fields = {
            "llm_provider": "NEXUS_LLM_PROVIDER",
            "llm_base_url": "NEXUS_LLM_BASE_URL",
            "llm_model": "NEXUS_LLM_MODEL",
            "llm_api_key": "NEXUS_LLM_API_KEY",
            "database_path": "NEXUS_DATABASE_PATH",
            "workspace": "NEXUS_WORKSPACE",
            "request_timeout": "NEXUS_REQUEST_TIMEOUT",
        }
        for field, name in env_fields.items():
            if (value := os.getenv(name)) is not None and value != "":
                values[field] = value
        return cls.model_validate(values)

    def provider_base_url(self) -> str:
        if self.llm_base_url:
            return self.llm_base_url.rstrip("/")
        if self.llm_provider == "openai":
            return "https://api.openai.com/v1"
        return "http://localhost:11434"

    def provider_model(self) -> str:
        if self.llm_model:
            return self.llm_model
        return "gpt-4o-mini" if self.llm_provider == "openai" else "llama3.2"

"""Configuration and environment loading."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    ollama_api_key: str
    ollama_host: str
    ollama_model: str


def load_settings() -> Settings:
    load_dotenv()
    return Settings(
        ollama_api_key=os.getenv("OLLAMA_API_KEY", ""),
        ollama_host=os.getenv("OLLAMA_HOST", "http://localhost:11434"),
        ollama_model=os.getenv("OLLAMA_MODEL", "llama3.1:8b"),
    )

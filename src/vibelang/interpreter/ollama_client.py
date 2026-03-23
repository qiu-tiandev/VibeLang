"""Minimal Ollama API client used by the interpretation layer."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import httpx


@dataclass(frozen=True)
class OllamaConfig:
    host: str
    model: str
    api_key: str


class OllamaClient:
    def __init__(self, config: OllamaConfig, timeout_s: float = 20.0) -> None:
        self._config = config
        self._timeout_s = timeout_s

    def extract_intent(self, prompt: str) -> dict[str, Any]:
        response_text = self._generate(prompt=prompt, json_mode=True)
        if isinstance(response_text, dict):
            return response_text

        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            return {}

    def generate_code(self, prompt: str) -> str:
        response_text = self._generate(prompt=prompt, json_mode=False)
        if isinstance(response_text, dict):
            return ""
        return str(response_text).strip()

    def _generate(self, prompt: str, json_mode: bool) -> dict[str, Any] | str:
        headers = {}
        if self._config.api_key:
            headers["Authorization"] = f"Bearer {self._config.api_key}"

        payload: dict[str, Any] = {
            "model": self._config.model,
            "prompt": prompt,
            "stream": False,
        }
        if json_mode:
            payload["format"] = "json"

        with httpx.Client(timeout=self._timeout_s) as client:
            response = client.post(f"{self._config.host}/api/generate", headers=headers, json=payload)

        response.raise_for_status()
        data = response.json()
        response_text = data.get("response", "{}" if json_mode else "")
        if isinstance(response_text, dict):
            return response_text
        return str(response_text)

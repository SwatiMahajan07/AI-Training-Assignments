"""Minimal client for talking to a locally running Ollama server.

Ollama exposes a simple REST API on http://localhost:11434 by default.
Docs: https://github.com/ollama/ollama/blob/main/docs/api.md

We use the /api/generate endpoint with streaming enabled so tokens can be
printed to the terminal as they arrive, similar to `ollama run`.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from typing import Iterator, Optional

import requests


class OllamaError(RuntimeError):
    """Raised when the Ollama server can't be reached or returns an error."""


@dataclass
class OllamaClient:
    host: str = "http://localhost:11434"
    model: str = "llama3"
    timeout: int = 300  # seconds; local inference can be slow on first load

    def _url(self, path: str) -> str:
        return f"{self.host.rstrip('/')}{path}"

    def is_available(self) -> bool:
        """Quick health check so we can fail with a clear message."""
        try:
            resp = requests.get(self._url("/api/tags"), timeout=5)
            return resp.status_code == 200
        except requests.exceptions.RequestException:
            return False

    def list_models(self) -> list[str]:
        try:
            resp = requests.get(self._url("/api/tags"), timeout=5)
            resp.raise_for_status()
            data = resp.json()
            return [m["name"] for m in data.get("models", [])]
        except requests.exceptions.RequestException as exc:
            raise OllamaError(f"Could not reach Ollama at {self.host}: {exc}") from exc

    def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        stream: bool = True,
        temperature: float = 0.2,
    ) -> Iterator[str]:
        """Yield response text chunks from the model.

        temperature is kept low by default since these are analytical
        tasks (explain/test/bugs) where we want consistent, focused output
        rather than creative variation.
        """
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": stream,
            "options": {"temperature": temperature},
        }
        if system:
            payload["system"] = system

        try:
            resp = requests.post(
                self._url("/api/generate"),
                json=payload,
                stream=stream,
                timeout=self.timeout,
            )
            resp.raise_for_status()
        except requests.exceptions.ConnectionError as exc:
            raise OllamaError(
                f"Could not connect to Ollama at {self.host}. "
                "Is the Ollama server running? Try `ollama serve`."
            ) from exc
        except requests.exceptions.HTTPError as exc:
            body = resp.text[:500] if resp is not None else ""
            raise OllamaError(f"Ollama returned an error: {exc}\n{body}") from exc

        if not stream:
            data = resp.json()
            yield data.get("response", "")
            return

        for line in resp.iter_lines():
            if not line:
                continue
            try:
                chunk = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "response" in chunk:
                yield chunk["response"]
            if chunk.get("done"):
                break

    def generate_full(self, prompt: str, system: Optional[str] = None, temperature: float = 0.2) -> str:
        """Non-streaming convenience wrapper that returns the full response text."""
        return "".join(self.generate(prompt, system=system, stream=False, temperature=temperature))

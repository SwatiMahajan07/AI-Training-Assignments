"""Thin wrapper around the Groq chat completions API."""

from __future__ import annotations

import json
import re

from groq import Groq

from app.config import settings
from app.services.prompt_builder import SYSTEM_PROMPT, build_user_prompt

_client: Groq | None = None


def _get_client() -> Groq:
    global _client
    if _client is None:
        if not settings.groq_api_key:
            raise RuntimeError(
                "GROQ_API_KEY is not set. Add it to your .env file (see .env.example)."
            )
        _client = Groq(api_key=settings.groq_api_key)
    return _client


def _strip_markdown_fences(text: str) -> str:
    """LLMs occasionally wrap JSON in ```json ... ``` fences despite instructions."""
    match = re.search(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL)
    return match.group(1) if match else text


def _call_groq(messages: list[dict]) -> str:
    client = _get_client()
    extra = {}
    if settings.groq_reasoning_effort:
        extra["reasoning_effort"] = settings.groq_reasoning_effort
    completion = client.chat.completions.create(
        model=settings.groq_model,
        messages=messages,
        temperature=settings.groq_temperature,
        response_format={"type": "json_object"},
        **extra,
    )
    return completion.choices[0].message.content


def generate_docs_for_endpoint(endpoint: dict) -> dict:
    """Calls the LLM to generate summary/headers/samples/errors for one endpoint.

    Retries once with a stricter follow-up message if the first response isn't
    valid JSON (rare, but LLMs occasionally add stray text even in JSON mode).
    """
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": build_user_prompt(endpoint)},
    ]

    raw = _call_groq(messages)
    try:
        return json.loads(_strip_markdown_fences(raw))
    except json.JSONDecodeError:
        pass

    # Retry once, explicitly pointing out the failure.
    messages.append({"role": "assistant", "content": raw})
    messages.append(
        {
            "role": "user",
            "content": "That was not valid JSON. Respond again with ONLY valid JSON, "
            "matching the required shape exactly, nothing else.",
        }
    )
    raw_retry = _call_groq(messages)
    try:
        return json.loads(_strip_markdown_fences(raw_retry))
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"LLM did not return valid JSON after retry. Raw output: {raw_retry[:500]}"
        ) from exc

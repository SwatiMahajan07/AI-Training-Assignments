import requests
from config import OLLAMA_BASE_URL, CHAT_MODEL


def chat(messages: list[dict]) -> str:
    """messages: list of {"role": "system"|"user"|"assistant", "content": str}"""
    resp = requests.post(
        f"{OLLAMA_BASE_URL}/api/chat",
        json={"model": CHAT_MODEL, "messages": messages, "stream": False},
        timeout=300,
    )
    resp.raise_for_status()
    data = resp.json()
    return data["message"]["content"]

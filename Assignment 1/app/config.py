from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, loaded from environment variables / .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Swagger Doc Generator"
    host: str = "127.0.0.1"
    port: int = 9151

    groq_api_key: str = ""
    groq_model: str = "qwen/qwen3.6-27b"
    groq_temperature: float = 0.3
    # Reasoning models spend the completion budget on thinking tokens, which
    # truncates the JSON body and trips Groq's json_object validator. Empty
    # string omits the parameter entirely (for models that don't accept it).
    groq_reasoning_effort: str = "none"

    cache_ttl_minutes: int = 30


settings = Settings()

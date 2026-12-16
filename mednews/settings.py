from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_env: str = "local"
    ai_provider: str = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:3b"
    gcp_project_id: str | None = None
    gcp_location: str = "europe-west9"
    gcs_bucket: str | None = None
    local_feed_path: str = "./data/feed.json"
    gemini_model: str = "gemini-2.5-flash"
    max_items_per_source: int = 25
    ncbi_email: str | None = None
    ncbi_api_key: str | None = None
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()

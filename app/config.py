"""Application settings, overridable via environment variables (prefix MDAPP_)."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MDAPP_")

    app_name: str = "Markdown Application"
    notes_dir: Path = Path("data/notes")
    max_note_bytes: int = 1_000_000
    # Grammar checking: the built-in offline checker is used unless a
    # LanguageTool server URL is set, e.g. http://localhost:8010
    languagetool_url: str | None = None
    languagetool_language: str = "en-US"
    languagetool_timeout: float = 10.0


settings = Settings()

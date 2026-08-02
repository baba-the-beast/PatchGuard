from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-4-20250514"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.0-flash-exp"
    github_token: str | None = None
    github_repo_owner: str | None = None
    github_repo_name: str | None = None
    patchguard_data_dir: Path = Path("data")
    patchguard_workspace_dir: Path = Path("workspaces")
    patchguard_allow_local_repos: bool = True
    allowed_repo_hosts: tuple[str, ...] = ("github.com",)

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.patchguard_data_dir.mkdir(parents=True, exist_ok=True)
    settings.patchguard_workspace_dir.mkdir(parents=True, exist_ok=True)
    return settings

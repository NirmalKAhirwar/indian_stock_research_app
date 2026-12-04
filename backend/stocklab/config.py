from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/stocklab/config.py -> project root is two levels up from backend/stocklab
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="STOCKLAB_",
        env_file=".env",
        extra="ignore",
    )

    project_root: Path = PROJECT_ROOT
    base_url: str = "https://www.screener.in"
    user_agent: str = (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
    )

    # Be a polite citizen: one request at a time, >= this delay.
    request_delay_seconds: float = 1.2
    timeout_seconds: float = 30.0
    max_retries: int = 4

    data_dir: Path = PROJECT_ROOT / "data"
    db_path: Path = PROJECT_ROOT / "data" / "stocklab.db"
    cookies_path: Path = PROJECT_ROOT / "cookies.json"
    screens_dir: Path = PROJECT_ROOT / "config" / "screens"

    cache_ttl_company_hours: int = 168
    cache_ttl_prices_hours: int = 12
    cache_ttl_search_hours: int = 720
    cache_ttl_universe_hours: int = 24

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def cache_dir(self) -> Path:
        return self.data_dir / "cache"

    @property
    def exports_dir(self) -> Path:
        return self.data_dir / "exports"

    def ensure_dirs(self) -> None:
        for path in (self.data_dir, self.raw_dir, self.cache_dir, self.exports_dir, self.screens_dir):
            path.mkdir(parents=True, exist_ok=True)


settings = Settings()

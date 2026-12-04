from __future__ import annotations

import gzip
import hashlib
import json
import random
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx

from .config import settings


@dataclass
class FetchResult:
    url: str
    status: int
    text: str
    fetched_at: datetime
    from_cache: bool = False
    headers: dict[str, str] = field(default_factory=dict)


class ScreenerClient:
    """Throttled, cached HTTP client for public Screener.in data."""

    def __init__(
        self,
        *,
        delay: float | None = None,
        cookies_path: Path | None = None,
        cache_dir: Path | None = None,
    ) -> None:
        self.delay = settings.request_delay_seconds if delay is None else delay
        self.cache_dir = Path(cache_dir or settings.cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._last_request = 0.0
        self.client = httpx.Client(
            base_url=settings.base_url,
            headers={
                "User-Agent": settings.user_agent,
                "Accept-Language": "en-IN,en;q=0.9",
                "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
            },
            timeout=settings.timeout_seconds,
            follow_redirects=True,
        )
        self._load_cookies(Path(cookies_path or settings.cookies_path))

    # ------------------------------------------------------------------ cookies
    def _load_cookies(self, path: Path) -> None:
        if not path.exists():
            return
        try:
            data = json.loads(path.read_text())
        except Exception:
            return
        if isinstance(data, dict):
            for name, value in data.items():
                self.client.cookies.set(name, str(value), domain="www.screener.in")
        elif isinstance(data, list):
            for cookie in data:
                if not isinstance(cookie, dict):
                    continue
                name = cookie.get("name")
                value = cookie.get("value")
                if not name or value is None:
                    continue
                self.client.cookies.set(
                    name,
                    str(value),
                    domain=cookie.get("domain") or "www.screener.in",
                    path=cookie.get("path") or "/",
                )

    # -------------------------------------------------------------------- cache
    def _cache_path(self, url: str) -> Path:
        digest = hashlib.sha256(url.encode("utf-8")).hexdigest()
        return self.cache_dir / f"{digest}.json.gz"

    def _read_cache(self, url: str, ttl_hours: float) -> FetchResult | None:
        path = self._cache_path(url)
        if not path.exists():
            return None
        try:
            with gzip.open(path, "rt", encoding="utf-8") as handle:
                record = json.load(handle)
            fetched_at = datetime.fromisoformat(record["fetched_at"])
            if datetime.now(timezone.utc) - fetched_at > timedelta(hours=ttl_hours):
                return None
            return FetchResult(
                url=url,
                status=int(record["status"]),
                text=record["text"],
                fetched_at=fetched_at,
                from_cache=True,
            )
        except Exception:
            return None

    def _write_cache(self, url: str, status: int, text: str) -> None:
        record = {
            "url": url,
            "status": status,
            "text": text,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        }
        path = self._cache_path(url)
        tmp = path.with_suffix(".tmp")
        try:
            with gzip.open(tmp, "wt", encoding="utf-8") as handle:
                json.dump(record, handle)
            tmp.replace(path)
        except Exception:
            tmp.unlink(missing_ok=True)

    # ----------------------------------------------------------------- throttle
    def _throttle(self) -> None:
        elapsed = time.monotonic() - self._last_request
        wait = self.delay - elapsed
        if wait > 0:
            time.sleep(wait + random.uniform(0, 0.2))
        self._last_request = time.monotonic()

    # ---------------------------------------------------------------------- get
    def get(
        self,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        ttl_hours: float | None = None,
        use_cache: bool = True,
        allow_redirects: bool = True,
    ) -> FetchResult:
        if params:
            url = str(httpx.URL(url, params=params))

        if use_cache and ttl_hours is not None:
            cached = self._read_cache(url, ttl_hours)
            if cached is not None:
                return cached

        last_error: Exception | None = None
        last_status: int | None = None
        for attempt in range(settings.max_retries):
            self._throttle()
            try:
                response = self.client.get(url, follow_redirects=allow_redirects)
                if response.status_code in (429, 500, 502, 503, 504):
                    last_status = response.status_code
                    time.sleep((2**attempt) + random.uniform(0, 0.5))
                    continue
                result = FetchResult(
                    url=str(response.url),
                    status=response.status_code,
                    text=response.text,
                    fetched_at=datetime.now(timezone.utc),
                    headers=dict(response.headers),
                )
                if use_cache and ttl_hours is not None and response.status_code == 200:
                    self._write_cache(url, response.status_code, response.text)
                return result
            except httpx.HTTPError as exc:  # network errors
                last_error = exc
                time.sleep((2**attempt) + random.uniform(0, 0.5))

        detail = f" (last status {last_status})" if last_status is not None else ""
        raise RuntimeError(f"GET failed after retries: {url}{detail}") from last_error

    def get_json(
        self,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        ttl_hours: float | None = None,
    ) -> Any:
        result = self.get(url, params=params, ttl_hours=ttl_hours)
        return json.loads(result.text)

    # --------------------------------------------------------------------- auth
    def check_auth(self) -> tuple[bool, str]:
        try:
            result = self.get(
                "/screen/new/",
                ttl_hours=None,
                use_cache=False,
                allow_redirects=False,
            )
        except Exception as exc:  # noqa: BLE001
            return False, f"request failed: {exc}"
        location = result.headers.get("location", "")
        if result.status in (301, 302, 303, 307, 308):
            return False, f"redirected to {location or 'login'}"
        if result.status == 200 and "Error 404" not in result.text:
            return True, "authenticated session detected"
        return False, f"status {result.status}"

    def close(self) -> None:
        self.client.close()

    def __enter__(self) -> "ScreenerClient":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()

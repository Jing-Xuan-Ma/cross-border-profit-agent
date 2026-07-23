"""Exchange rate provider with caching and fallback."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from cross_border_profit_agent.money import money


CACHE_FILE = Path.home() / ".cross_border_agent" / "fx_cache.json"
CACHE_TTL_SEC = 3600
FALLBACK_RATE = Decimal("7.20")

FREE_API_URL = "https://api.exchangerate-api.com/v4/latest/USD"


@dataclass(slots=True)
class ExchangeRate:
    rate: Decimal
    source: str
    timestamp: float
    cached: bool = False


def _ensure_cache_dir() -> None:
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)


def _read_cache() -> dict[str, Any]:
    _ensure_cache_dir()
    if CACHE_FILE.exists():
        try:
            return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def _write_cache(data: dict[str, Any]) -> None:
    _ensure_cache_dir()
    try:
        CACHE_FILE.write_text(json.dumps(data), encoding="utf-8")
    except OSError:
        pass


def _fetch_fixer() -> Decimal | None:
    try:
        req = Request(FREE_API_URL, headers={"User-Agent": "cross-border-profit-agent/0.1"}, method="GET")
        with urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        cny_rate = data.get("rates", {}).get("CNY")
        if cny_rate:
            rate_data = Decimal(str(cny_rate))
            return rate_data
    except Exception:
        pass
    return None


def get_rate_cny_per_usd(force_refresh: bool = False) -> ExchangeRate:
    now = time.time()
    cache = _read_cache()

    if not force_refresh:
        cached = cache.get("cny_per_usd")
        if cached and (now - cached.get("timestamp", 0)) < CACHE_TTL_SEC:
            return ExchangeRate(
                rate=Decimal(str(cached["rate"])),
                source=cached.get("source", "cache"),
                timestamp=cached["timestamp"],
                cached=True,
            )

    live = _fetch_fixer()
    if live is not None:
        cache_entry = {"rate": float(live), "source": "exchangerate-api", "timestamp": now}
        cache["cny_per_usd"] = cache_entry
        _write_cache(cache)
        return ExchangeRate(rate=money(live), source="exchangerate-api", timestamp=now)

    cached = cache.get("cny_per_usd")
    if cached:
        return ExchangeRate(
            rate=Decimal(str(cached["rate"])),
            source=cached.get("source", "cache"),
            timestamp=cached["timestamp"],
            cached=True,
        )

    return ExchangeRate(rate=FALLBACK_RATE, source="fallback", timestamp=now)


def get_rate_cny_per_usd_decimal(force_refresh: bool = False) -> Decimal:
    return get_rate_cny_per_usd(force_refresh=force_refresh).rate


def list_supported_currencies() -> dict[str, str]:
    try:
        req = Request(FREE_API_URL, headers={"User-Agent": "cross-border-profit-agent/0.1"}, method="GET")
        with urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data.get("rates", {})
    except Exception:
        return {"USD": "1", "CNY": str(FALLBACK_RATE)}
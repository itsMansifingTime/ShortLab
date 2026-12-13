from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

import httpx

from . import cache, charting
from .config import get_settings

# Basic plan: historical SIP/BOATS allowed only when end is ≥15 minutes old.
DELAY_SECONDS = 16 * 60  # 16m buffer over the 15m rule

TIMEFRAME_MAP = {
    "1m": "1Min",
    "5m": "5Min",
    "15m": "15Min",
    "1h": "1Hour",
    "1d": "1Day",
}

LOOKBACK = {
    "1m": timedelta(days=2),
    "5m": timedelta(days=7),
    "15m": timedelta(days=14),
    "1h": timedelta(days=45),
    "1d": timedelta(days=730),
}

Feed = Literal["sip", "boats", "iex", "unified"]
Mode = Literal["delayed", "replay"]

_CLIENT: httpx.AsyncClient | None = None


class AlpacaError(Exception):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


def _headers() -> dict[str, str]:
    s = get_settings()
    if not s.alpaca_api_key or not s.alpaca_api_secret:
        raise AlpacaError(
            "Alpaca API credentials missing. Set ALPACA_API_KEY and ALPACA_API_SECRET in backend/.env"
        )
    return {
        "APCA-API-KEY-ID": s.alpaca_api_key,
        "APCA-API-SECRET-KEY": s.alpaca_api_secret,
    }


async def _client() -> httpx.AsyncClient:
    global _CLIENT
    if _CLIENT is None or _CLIENT.is_closed:
        _CLIENT = httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=5.0))
    return _CLIENT


def delayed_cutoff(now: datetime | None = None) -> datetime:
    now = now or datetime.now(timezone.utc)
    return now - timedelta(seconds=DELAY_SECONDS)


def clamp_end_for_basic(end: datetime, now: datetime | None = None) -> datetime:
    cutoff = delayed_cutoff(now)
    if end.tzinfo is None:
        end = end.replace(tzinfo=timezone.utc)
    return min(end, cutoff)


def _parse_bar(bar: dict[str, Any]) -> dict[str, Any]:
    t = bar["t"]
    if isinstance(t, str):
        dt = datetime.fromisoformat(t.replace("Z", "+00:00"))
    else:
        dt = t
    return {
        "time": int(dt.timestamp()),
        "open": float(bar["o"]),
        "high": float(bar["h"]),
        "low": float(bar["l"]),
        "close": float(bar["c"]),
        "volume": float(bar.get("v", 0)),
        "trade_count": int(bar.get("n") or 0),
        "vwap": float(bar["vw"]) if bar.get("vw") is not None else None,
    }


async def fetch_bars_feed(
    symbol: str,
    timeframe: str,
    feed: Literal["sip", "boats", "iex"],
    start: datetime,
    end: datetime,
    limit: int = 10000,
) -> list[dict[str, Any]]:
    if timeframe not in TIMEFRAME_MAP:
        raise AlpacaError(f"Unsupported timeframe: {timeframe}")

    settings = get_settings()
    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    if end.tzinfo is None:
        end = end.replace(tzinfo=timezone.utc)

    if feed in ("sip", "boats"):
        end = clamp_end_for_basic(end)
    if start >= end:
        raise AlpacaError("start must be before end (after 15-minute delay clamp)")

    cache_key = (
        f"bars:{symbol.upper()}:{timeframe}:{feed}:"
        f"{start.strftime('%Y%m%d%H%M')}:{end.strftime('%Y%m%d%H%M')}:{limit}"
    )
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    params: dict[str, Any] = {
        "timeframe": TIMEFRAME_MAP[timeframe],
        "start": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "end": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "limit": min(limit, 10000),
        "adjustment": "split",
        "feed": feed,
        "sort": "asc",
    }

    url = f"{settings.alpaca_data_url.rstrip('/')}/v2/stocks/{symbol.upper()}/bars"
    bars: list[dict[str, Any]] = []
    page_token: str | None = None
    client = await _client()

    while True:
        req_params = dict(params)
        if page_token:
            req_params["page_token"] = page_token
        resp = await client.get(url, headers=_headers(), params=req_params)
        if resp.status_code >= 400:
            detail = resp.text
            try:
                detail = resp.json().get("message", detail)
            except Exception:
                pass
            raise AlpacaError(f"[{feed}] {detail}", resp.status_code)

        data = resp.json()
        raw = data.get("bars") or []
        bars.extend(_parse_bar(b) for b in raw)
        page_token = data.get("next_page_token")
        if not page_token or len(bars) >= limit:
            break

    by_time: dict[int, dict[str, Any]] = {b["time"]: b for b in bars}
    result = [by_time[t] for t in sorted(by_time)]
    cache.set(cache_key, result, ttl_seconds=45)
    return result


async def fetch_market_bars(
    symbol: str,
    timeframe: str = "1m",
    feed: Feed = "unified",
    mode: Mode = "delayed",
    start: datetime | None = None,
    end: datetime | None = None,
) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    cutoff = delayed_cutoff(now)

    if mode == "replay":
        if not start or not end:
            raise AlpacaError("replay mode requires start and end")
        req_end = clamp_end_for_basic(end, now)
        req_start = start if start.tzinfo else start.replace(tzinfo=timezone.utc)
    else:
        req_end = cutoff
        req_start = start or (req_end - LOOKBACK[timeframe])

    if req_start.tzinfo is None:
        req_start = req_start.replace(tzinfo=timezone.utc)

    meta_key = (
        f"market:{symbol.upper()}:{timeframe}:{feed}:{mode}:"
        f"{req_start.strftime('%Y%m%d%H%M')}:{req_end.strftime('%Y%m%d%H%M')}"
    )
    cached = cache.get(meta_key)
    if cached is not None:
        return cached

    meta: dict[str, Any] = {
        "symbol": symbol.upper(),
        "timeframe": timeframe,
        "feed": feed,
        "mode": mode,
        "delay_seconds": DELAY_SECONDS,
        "as_of": cutoff.isoformat(),
        "request_start": req_start.isoformat(),
        "request_end": req_end.isoformat(),
        "plan": "basic",
    }

    if feed == "unified":
        sip_bars, boats_bars = await _fetch_pair(symbol, timeframe, req_start, req_end)
        merged = charting.merge_sip_boats(sip_bars, boats_bars)
        payload = {
            **meta,
            "bars": merged["bars"],
            "stats": merged["stats"],
            "feeds_used": ["sip", "boats"],
        }
        cache.set(meta_key, payload, ttl_seconds=45)
        return payload

    if feed not in ("sip", "boats", "iex"):
        raise AlpacaError(f"Unsupported feed: {feed}")

    raw = await fetch_bars_feed(symbol, timeframe, feed, req_start, req_end)
    bars = charting.attach_feed_meta(raw, feed)
    payload = {
        **meta,
        "bars": bars,
        "stats": {
            "bar_count": len(bars),
            "sip_count": len(bars) if feed == "sip" else 0,
            "boats_count": len(bars) if feed == "boats" else 0,
            "sessions": _session_counts(bars),
        },
        "feeds_used": [feed],
    }
    cache.set(meta_key, payload, ttl_seconds=45)
    return payload


async def _fetch_pair(
    symbol: str,
    timeframe: str,
    start: datetime,
    end: datetime,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    sip_res, boats_res = await asyncio.gather(
        fetch_bars_feed(symbol, timeframe, "sip", start, end),
        fetch_bars_feed(symbol, timeframe, "boats", start, end),
        return_exceptions=True,
    )

    sip_bars: list[dict[str, Any]] = sip_res if isinstance(sip_res, list) else []
    boats_bars: list[dict[str, Any]] = boats_res if isinstance(boats_res, list) else []

    if not sip_bars and not boats_bars:
        msgs = []
        if isinstance(sip_res, Exception):
            msgs.append(f"sip: {sip_res}")
        if isinstance(boats_res, Exception):
            msgs.append(f"boats: {boats_res}")
        raise AlpacaError("; ".join(msgs) or "No bars from sip or boats")

    return sip_bars, boats_bars


def _session_counts(bars: list[dict[str, Any]]) -> dict[str, int]:
    counts = {"overnight": 0, "pause": 0, "early": 0, "core": 0, "late": 0}
    for b in bars:
        s = b.get("session") or charting.classify_session(int(b["time"]))
        counts[s] = counts.get(s, 0) + 1
    return counts


async def fetch_bars(
    symbol: str,
    timeframe: str = "1d",
    start: datetime | None = None,
    end: datetime | None = None,
    limit: int = 10000,
) -> list[dict[str, Any]]:
    result = await fetch_market_bars(
        symbol=symbol,
        timeframe=timeframe,
        feed="unified",
        mode="delayed" if end is None else "replay",
        start=start,
        end=end or delayed_cutoff(),
    )
    return [
        {
            "time": b["time"],
            "open": b["open"],
            "high": b["high"],
            "low": b["low"],
            "close": b["close"],
            "volume": b["volume"],
        }
        for b in result["bars"][:limit]
    ]


async def fetch_last_delayed_bar(symbol: str) -> dict[str, Any] | None:
    """Cheap last price: short SIP tail first; BOATS only if SIP empty (overnight)."""
    key = f"lastbar:{symbol.upper()}"
    cached = cache.get(key)
    if cached is not None:
        return cached

    cutoff = delayed_cutoff()
    start = cutoff - timedelta(minutes=30)
    try:
        sip = await fetch_bars_feed(symbol, "1m", "sip", start, cutoff, limit=50)
    except AlpacaError:
        sip = []
    if sip:
        last = {**sip[-1], "feed": "sip"}
        cache.set(key, last, ttl_seconds=25)
        return last

    try:
        boats = await fetch_bars_feed(symbol, "1m", "boats", start, cutoff, limit=50)
    except AlpacaError:
        boats = []
    if boats:
        last = {**boats[-1], "feed": "boats"}
        cache.set(key, last, ttl_seconds=25)
        return last

    cache.set(key, None, ttl_seconds=15)
    return None


async def fetch_iex_snapshots(symbols: list[str]) -> dict[str, dict[str, Any]]:
    """One round-trip for watchlist day stats / rough marks."""
    if not symbols:
        return {}
    key = f"iexsnap:{','.join(sorted(s.upper() for s in symbols))}"
    cached = cache.get(key)
    if cached is not None:
        return cached

    settings = get_settings()
    url = f"{settings.alpaca_data_url.rstrip('/')}/v2/stocks/snapshots"
    client = await _client()
    resp = await client.get(
        url,
        headers=_headers(),
        params={"symbols": ",".join(s.upper() for s in symbols), "feed": "iex"},
    )
    if resp.status_code >= 400:
        raise AlpacaError(resp.text, resp.status_code)

    raw = resp.json() or {}
    out: dict[str, dict[str, Any]] = {}
    for sym, data in raw.items():
        latest_trade = data.get("latestTrade") or {}
        latest_quote = data.get("latestQuote") or {}
        daily = data.get("dailyBar") or {}
        prev = data.get("prevDailyBar") or {}
        price = float(latest_trade.get("p") or daily.get("c") or 0)
        prev_close = float(prev.get("c") or 0)
        change = price - prev_close if prev_close else 0
        change_pct = (change / prev_close * 100) if prev_close else 0
        out[sym.upper()] = {
            "symbol": sym.upper(),
            "price": price,
            "change": change,
            "change_pct": change_pct,
            "bid": float(latest_quote.get("bp") or 0),
            "ask": float(latest_quote.get("ap") or 0),
            "volume": float(daily.get("v") or 0),
            "day_open": float(daily.get("o") or 0),
            "day_high": float(daily.get("h") or 0),
            "day_low": float(daily.get("l") or 0),
            "session_close": float(daily.get("c") or 0),
            "prev_close": prev_close,
            "latest_trade_time": latest_trade.get("t"),
            "feed": "iex",
            "mode": "watchlist",
        }
    cache.set(key, out, ttl_seconds=20)
    return out


async def fetch_snapshot(symbol: str) -> dict[str, Any]:
    """Delayed last bar for trading marks + light IEX day stats."""
    key = f"snap:{symbol.upper()}"
    cached = cache.get(key)
    if cached is not None:
        return cached

    cutoff = delayed_cutoff()
    price = 0.0
    last_bar_time = None
    feed_used = "sip"

    last = await fetch_last_delayed_bar(symbol)
    if last:
        price = float(last["close"])
        last_bar_time = datetime.fromtimestamp(last["time"], tz=timezone.utc).isoformat()
        feed_used = last.get("feed", "sip")

    iex: dict[str, Any] = {}
    try:
        snaps = await fetch_iex_snapshots([symbol])
        iex = snaps.get(symbol.upper(), {})
    except AlpacaError:
        iex = {}

    if price <= 0:
        price = float(iex.get("price") or 0)
        feed_used = "iex"

    prev_close = float(iex.get("prev_close") or 0)
    change = price - prev_close if prev_close else 0
    change_pct = (change / prev_close * 100) if prev_close else 0

    out = {
        "symbol": symbol.upper(),
        "price": price,
        "change": change,
        "change_pct": change_pct,
        "bid": float(iex.get("bid") or 0),
        "ask": float(iex.get("ask") or 0),
        "volume": float(iex.get("volume") or 0),
        "day_open": float(iex.get("day_open") or 0),
        "day_high": float(iex.get("day_high") or 0),
        "day_low": float(iex.get("day_low") or 0),
        "session_close": float(iex.get("session_close") or 0),
        "prev_close": prev_close,
        "latest_trade_time": last_bar_time or iex.get("latest_trade_time"),
        "feed": feed_used,
        "mode": "delayed",
        "as_of": cutoff.isoformat(),
        "delay_seconds": DELAY_SECONDS,
    }
    cache.set(key, out, ttl_seconds=20)
    return out


async def fetch_quotes_batch(symbols: list[str]) -> dict[str, dict[str, Any]]:
    """Watchlist quotes: single IEX multi-snapshot (fast). Chart uses delayed SIP/BOATS."""
    if not symbols:
        return {}

    key = f"batch:{','.join(sorted(s.upper() for s in symbols))}"
    cached = cache.get(key)
    if cached is not None:
        return cached

    try:
        base = await fetch_iex_snapshots(symbols)
    except AlpacaError:
        base = {
            s.upper(): {
                "symbol": s.upper(),
                "price": 0,
                "change": 0,
                "change_pct": 0,
                "error": True,
            }
            for s in symbols
        }

    cache.set(key, base, ttl_seconds=30)
    return base

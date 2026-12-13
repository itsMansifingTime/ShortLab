"""Unified charting layer for Alpaca SIP + BOATS bars.

Rules (Basic / free plan):
- SIP and BOATS are independent venues; SIP does not include ATS overnight prints.
- Never sum volume across overlapping timestamps.
- On collision, prefer SIP OHLCV (NMS tape). Use BOATS when SIP has no bar
  (typical overnight / maintenance-pause window).
- Do not invent candles for gaps — leave holes for the chart.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")

FeedName = Literal["sip", "boats", "iex"]
SessionName = Literal["overnight", "pause", "early", "core", "late"]


def classify_session(ts: int) -> SessionName:
    """Classify a unix-second bar open into US equity session (ET)."""
    dt = datetime.fromtimestamp(ts, tz=timezone.utc).astimezone(ET)
    minutes = dt.hour * 60 + dt.minute
    # Overnight / night: 20:00–04:00 ET (with 20:00–21:00 NMS pause)
    if 20 * 60 <= minutes < 21 * 60:
        return "pause"
    if minutes >= 21 * 60 or minutes < 4 * 60:
        return "overnight"
    if 4 * 60 <= minutes < 9 * 60 + 30:
        return "early"
    if 9 * 60 + 30 <= minutes < 16 * 60:
        return "core"
    return "late"  # 16:00–20:00


def _bar(
    time: int,
    open_: float,
    high: float,
    low: float,
    close: float,
    volume: float,
    feed: str,
    sources: list[str],
) -> dict[str, Any]:
    return {
        "time": time,
        "open": open_,
        "high": high,
        "low": low,
        "close": close,
        "volume": volume,
        "feed": feed,
        "sources": sources,
        "session": classify_session(time),
    }


def index_by_time(bars: list[dict[str, Any]]) -> dict[int, dict[str, Any]]:
    out: dict[int, dict[str, Any]] = {}
    for b in bars:
        t = int(b["time"])
        # Last write wins within a single feed (already deduped upstream)
        out[t] = b
    return out


def merge_sip_boats(
    sip_bars: list[dict[str, Any]],
    boats_bars: list[dict[str, Any]],
) -> dict[str, Any]:
    """Merge SIP + BOATS into one series without double-counting volume."""
    sip = index_by_time(sip_bars)
    boats = index_by_time(boats_bars)
    times = sorted(set(sip) | set(boats))

    merged: list[dict[str, Any]] = []
    stats = {
        "sip_only": 0,
        "boats_only": 0,
        "overlap_prefer_sip": 0,
        "gaps": 0,
        "sessions": {
            "overnight": 0,
            "pause": 0,
            "early": 0,
            "core": 0,
            "late": 0,
        },
    }

    prev_t: int | None = None
    for t in times:
        s = sip.get(t)
        b = boats.get(t)
        session = classify_session(t)
        stats["sessions"][session] += 1

        if prev_t is not None and t - prev_t > 60:
            # Count missing minutes between bars (1m-oriented metric; still useful)
            stats["gaps"] += max(0, (t - prev_t) // 60 - 1)
        prev_t = t

        if s and b:
            # Collision: keep SIP tape; do NOT add BOATS volume.
            merged.append(
                _bar(
                    t,
                    float(s["open"]),
                    float(s["high"]),
                    float(s["low"]),
                    float(s["close"]),
                    float(s["volume"]),
                    feed="sip",
                    sources=["sip", "boats"],
                )
            )
            stats["overlap_prefer_sip"] += 1
        elif s:
            merged.append(
                _bar(
                    t,
                    float(s["open"]),
                    float(s["high"]),
                    float(s["low"]),
                    float(s["close"]),
                    float(s["volume"]),
                    feed="sip",
                    sources=["sip"],
                )
            )
            stats["sip_only"] += 1
        else:
            assert b is not None
            merged.append(
                _bar(
                    t,
                    float(b["open"]),
                    float(b["high"]),
                    float(b["low"]),
                    float(b["close"]),
                    float(b["volume"]),
                    feed="boats",
                    sources=["boats"],
                )
            )
            stats["boats_only"] += 1

    return {
        "bars": merged,
        "stats": {
            **stats,
            "bar_count": len(merged),
            "sip_count": len(sip),
            "boats_count": len(boats),
            "overlap_count": stats["overlap_prefer_sip"],
        },
    }


def attach_feed_meta(bars: list[dict[str, Any]], feed: str) -> list[dict[str, Any]]:
    out = []
    for b in bars:
        out.append(
            {
                **b,
                "feed": feed,
                "sources": [feed],
                "session": classify_session(int(b["time"])),
            }
        )
    return out

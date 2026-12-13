"""Fetch FAMI 1m SIP + BOATS + unified bars for Dec 7–9 2026 (incl overnight)."""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.alpaca import fetch_bars_feed, fetch_market_bars  # noqa: E402
from app.charting import classify_session  # noqa: E402
from app.config import get_settings  # noqa: E402


async def main() -> None:
    get_settings.cache_clear()
    start = datetime(2026, 12, 7, 0, 0, tzinfo=timezone.utc)
    end = datetime(2026, 12, 10, 0, 0, tzinfo=timezone.utc)

    print("Settings key present:", bool(get_settings().alpaca_api_key))
    print("Window:", start.isoformat(), "→", end.isoformat())

    sip = await fetch_bars_feed("FAMI", "1m", "sip", start, end)
    print(f"SIP bars: {len(sip)}")
    boats = await fetch_bars_feed("FAMI", "1m", "boats", start, end)
    print(f"BOATS bars: {len(boats)}")

    unified = await fetch_market_bars(
        "FAMI",
        timeframe="1m",
        feed="unified",
        mode="replay",
        start=start,
        end=end,
    )
    bars = unified["bars"]
    stats = unified["stats"]
    print("Unified stats:", json.dumps(stats, indent=2))

    sessions = {"overnight": 0, "pause": 0, "early": 0, "core": 0, "late": 0}
    for b in bars:
        sessions[classify_session(b["time"])] += 1
    print("Session counts:", sessions)

    if bars:
        first = datetime.fromtimestamp(bars[0]["time"], tz=timezone.utc)
        last = datetime.fromtimestamp(bars[-1]["time"], tz=timezone.utc)
        print(f"First bar: {first.isoformat()} close={bars[0]['close']} feed={bars[0]['feed']}")
        print(f"Last bar:  {last.isoformat()} close={bars[-1]['close']} feed={bars[-1]['feed']}")
        overnight = [b for b in bars if b["session"] in ("overnight", "pause")]
        print(f"Overnight/pause bars: {len(overnight)}")
        if overnight:
            sample = overnight[len(overnight) // 2]
            print(
                "Overnight sample:",
                datetime.fromtimestamp(sample["time"], tz=timezone.utc).isoformat(),
                sample["close"],
                sample["feed"],
                sample["volume"],
            )

    out = ROOT / "data" / "fami_replay_2026-12-07_09.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(unified, indent=2)[:500_000])
    print("Wrote summary to", out)


if __name__ == "__main__":
    asyncio.run(main())

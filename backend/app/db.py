from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import aiosqlite

from .config import get_settings
from .catalog_schema import CATALOG_SCHEMA

SCHEMA = """
CREATE TABLE IF NOT EXISTS account (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  cash REAL NOT NULL,
  equity REAL NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS watchlist (
  symbol TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  notes TEXT DEFAULT '',
  sort_order INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS positions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  symbol TEXT NOT NULL,
  side TEXT NOT NULL CHECK (side IN ('long', 'short')),
  qty REAL NOT NULL,
  avg_entry REAL NOT NULL,
  opened_at TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'closed')),
  closed_at TEXT,
  realized_pnl REAL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS orders (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  symbol TEXT NOT NULL,
  side TEXT NOT NULL CHECK (side IN ('buy', 'sell', 'sell_short', 'buy_to_cover')),
  order_type TEXT NOT NULL CHECK (order_type IN ('market', 'limit', 'stop')),
  qty REAL NOT NULL,
  limit_price REAL,
  stop_price REAL,
  status TEXT NOT NULL DEFAULT 'filled'
    CHECK (status IN ('pending', 'filled', 'cancelled', 'rejected')),
  fill_price REAL,
  filled_at TEXT,
  created_at TEXT NOT NULL,
  notes TEXT DEFAULT '',
  position_id INTEGER REFERENCES positions(id)
);

CREATE TABLE IF NOT EXISTS trades (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  order_id INTEGER REFERENCES orders(id),
  symbol TEXT NOT NULL,
  side TEXT NOT NULL,
  qty REAL NOT NULL,
  price REAL NOT NULL,
  pnl REAL DEFAULT 0,
  executed_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS journal (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  symbol TEXT,
  title TEXT NOT NULL,
  body TEXT NOT NULL,
  tags TEXT DEFAULT '[]',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS equity_snapshots (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  equity REAL NOT NULL,
  cash REAL NOT NULL,
  recorded_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS bar_cache (
  cache_key TEXT PRIMARY KEY,
  symbol TEXT NOT NULL,
  timeframe TEXT NOT NULL,
  bars_json TEXT NOT NULL,
  meta_json TEXT NOT NULL DEFAULT '{}',
  fetched_at TEXT NOT NULL
);
""" + CATALOG_SCHEMA

DEFAULT_WATCHLIST = [
    ("FAMI", "Farmmi Inc.", "Extreme Dec 8–9 2026 spike — primary short research", 0),
    ("GME", "GameStop Corp.", "High short interest / speculative", 1),
    ("AMC", "AMC Entertainment", "Meme / high volatility", 2),
    ("BYND", "Beyond Meat", "Speculative growth / overvaluation watch", 3),
    ("NKLA", "Nikola Corp.", "Speculative / distressed", 4),
    ("SOUN", "SoundHound AI", "AI narrative / volatile", 5),
]


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


async def get_db() -> aiosqlite.Connection:
    settings = get_settings()
    path = Path(settings.database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = await aiosqlite.connect(path)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA foreign_keys = ON")
    return db


async def init_db() -> None:
    settings = get_settings()
    db = await get_db()
    try:
        # Migrate legacy bar_cache PK (symbol,timeframe) → cache_key
        cur = await db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='bar_cache'"
        )
        if await cur.fetchone():
            cur = await db.execute("PRAGMA table_info(bar_cache)")
            cols = {row[1] for row in await cur.fetchall()}
            if "cache_key" not in cols:
                await db.execute("DROP TABLE bar_cache")
                await db.commit()

        await db.executescript(SCHEMA)
        cur = await db.execute("SELECT COUNT(*) AS c FROM account")
        row = await cur.fetchone()
        if row and row["c"] == 0:
            now = utcnow()
            cash = settings.initial_cash
            await db.execute(
                "INSERT INTO account (id, cash, equity, updated_at) VALUES (1, ?, ?, ?)",
                (cash, cash, now),
            )
            await db.execute(
                "INSERT INTO equity_snapshots (equity, cash, recorded_at) VALUES (?, ?, ?)",
                (cash, cash, now),
            )
            for symbol, name, notes, order in DEFAULT_WATCHLIST:
                await db.execute(
                    """
                    INSERT OR IGNORE INTO watchlist (symbol, name, notes, sort_order, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (symbol, name, notes, order, now),
                )
            await db.commit()

        # Incident catalog metrics + FAMI seed (idempotent)
        from .catalog_seed import seed_catalog

        await seed_catalog(db)
    finally:
        await db.close()


def row_to_dict(row: aiosqlite.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return {k: row[k] for k in row.keys()}


def rows_to_list(rows: list[aiosqlite.Row]) -> list[dict[str, Any]]:
    return [{k: r[k] for k in r.keys()} for r in rows]


def parse_tags(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        data = json.loads(raw)
        return data if isinstance(data, list) else []
    except json.JSONDecodeError:
        return []

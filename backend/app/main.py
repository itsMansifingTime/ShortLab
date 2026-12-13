from __future__ import annotations

import json
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from . import alpaca, catalog, trading
from .alpaca import AlpacaError
from .db import get_db, init_db, parse_tags, row_to_dict, rows_to_list, utcnow
from .models import (
    ComparisonQuery,
    ComparisonViewSave,
    HypothesisSave,
    IncidentCreate,
    IncidentUpdate,
    JournalCreate,
    JournalUpdate,
    MetricCreate,
    MetricReorder,
    MetricUpdate,
    MetricValueUpsert,
    OrderCreate,
    WatchlistCreate,
)
from .trading import TradingError


def _parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


@asynccontextmanager
async def lifespan(_: FastAPI):
    from .config import get_settings

    get_settings.cache_clear()
    await init_db()
    yield


app = FastAPI(title="ShortLab API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


# ── Account / portfolio ──────────────────────────────────────────────


@app.get("/api/account")
async def account() -> dict[str, Any]:
    try:
        return await trading.get_account()
    except AlpacaError as e:
        # Still return cash account if marks fail
        db = await get_db()
        try:
            cur = await db.execute("SELECT * FROM account WHERE id = 1")
            acct = row_to_dict(await cur.fetchone()) or {}
            return {
                **acct,
                "equity": acct.get("cash", 0),
                "market_value": 0,
                "unrealized_pnl": 0,
                "buying_power": acct.get("cash", 0) * 2,
                "total_return": 0,
                "total_return_pct": 0,
                "mode": "paper",
                "open_positions": 0,
                "data_warning": str(e),
            }
        finally:
            await db.close()


@app.get("/api/equity-history")
async def equity_history(limit: int = Query(200, ge=1, le=2000)) -> list[dict[str, Any]]:
    return await trading.equity_history(limit)


# ── Market data ──────────────────────────────────────────────────────


@app.get("/api/bars/{symbol}")
async def bars(
    symbol: str,
    timeframe: str = Query("1m", pattern="^(1m|5m|15m|1h|1d)$"),
    feed: str = Query("unified", pattern="^(unified|sip|boats|iex)$"),
    mode: str = Query("delayed", pattern="^(delayed|replay)$"),
    start: str | None = None,
    end: str | None = None,
    refresh: bool = False,
) -> dict[str, Any]:
    """
    delayed: Basic-safe SIP/BOATS ending ≥16 minutes behind now.
    replay: historical window (still delay-clamped if end is too recent).
    feed=unified merges SIP + BOATS without summing overlapping volume.
    """
    symbol = symbol.upper()
    start_dt = _parse_iso(start)
    end_dt = _parse_iso(end)
    cache_key = f"{symbol}|{timeframe}|{feed}|{mode}|{start or ''}|{end or ''}"

    db = await get_db()
    try:
        if not refresh and mode == "delayed":
            cur = await db.execute(
                "SELECT bars_json, meta_json, fetched_at FROM bar_cache WHERE cache_key = ?",
                (cache_key,),
            )
            cached = await cur.fetchone()
            if cached:
                meta = json.loads(cached["meta_json"] or "{}")
                return {
                    **meta,
                    "bars": json.loads(cached["bars_json"]),
                    "cached": True,
                    "fetched_at": cached["fetched_at"],
                }

        try:
            payload = await alpaca.fetch_market_bars(
                symbol=symbol,
                timeframe=timeframe,
                feed=feed,  # type: ignore[arg-type]
                mode=mode,  # type: ignore[arg-type]
                start=start_dt,
                end=end_dt,
            )
        except AlpacaError as e:
            raise HTTPException(status_code=e.status_code or 502, detail=str(e)) from e

        now = utcnow()
        meta = {k: v for k, v in payload.items() if k != "bars"}
        await db.execute(
            """
            INSERT INTO bar_cache (cache_key, symbol, timeframe, bars_json, meta_json, fetched_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(cache_key) DO UPDATE SET
              bars_json = excluded.bars_json,
              meta_json = excluded.meta_json,
              fetched_at = excluded.fetched_at
            """,
            (cache_key, symbol, timeframe, json.dumps(payload["bars"]), json.dumps(meta), now),
        )
        await db.commit()
        return {**payload, "cached": False, "fetched_at": now}
    finally:
        await db.close()


@app.get("/api/replay/{symbol}")
async def replay_window(
    symbol: str,
    timeframe: str = Query("1m", pattern="^(1m|5m|15m|1h|1d)$"),
    feed: str = Query("unified", pattern="^(unified|sip|boats|iex)$"),
    start: str = Query(..., description="ISO start, e.g. 2026-12-07T00:00:00Z"),
    end: str = Query(..., description="ISO end, e.g. 2026-12-10T00:00:00Z"),
) -> dict[str, Any]:
    """Historical replay using genuine Alpaca bars (Basic 15m delay respected)."""
    try:
        payload = await alpaca.fetch_market_bars(
            symbol=symbol.upper(),
            timeframe=timeframe,
            feed=feed,  # type: ignore[arg-type]
            mode="replay",
            start=_parse_iso(start),
            end=_parse_iso(end),
        )
    except AlpacaError as e:
        raise HTTPException(status_code=e.status_code or 502, detail=str(e)) from e
    return payload


@app.get("/api/quote/{symbol}")
async def quote(symbol: str) -> dict[str, Any]:
    try:
        return await alpaca.fetch_snapshot(symbol.upper())
    except AlpacaError as e:
        raise HTTPException(status_code=e.status_code or 502, detail=str(e)) from e


# ── Watchlist ────────────────────────────────────────────────────────


@app.get("/api/watchlist")
async def watchlist(quotes: bool = Query(True)) -> list[dict[str, Any]]:
    db = await get_db()
    try:
        cur = await db.execute(
            "SELECT * FROM watchlist ORDER BY sort_order ASC, symbol ASC"
        )
        items = rows_to_list(await cur.fetchall())
    finally:
        await db.close()

    if not quotes:
        return items

    symbols = [i["symbol"] for i in items]
    batch: dict[str, Any] = {}
    if symbols:
        try:
            batch = await alpaca.fetch_quotes_batch(symbols)
        except AlpacaError:
            batch = {}

    for item in items:
        item["quote"] = batch.get(item["symbol"], {})
    return items


@app.post("/api/watchlist")
async def add_watchlist(body: WatchlistCreate) -> dict[str, Any]:
    symbol = body.symbol.upper().strip()
    name = body.name.strip() or symbol
    db = await get_db()
    try:
        cur = await db.execute("SELECT COALESCE(MAX(sort_order), -1) + 1 AS n FROM watchlist")
        row = await cur.fetchone()
        order = row["n"] if row else 0
        await db.execute(
            """
            INSERT INTO watchlist (symbol, name, notes, sort_order, created_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(symbol) DO UPDATE SET name = excluded.name, notes = excluded.notes
            """,
            (symbol, name, body.notes, order, utcnow()),
        )
        await db.commit()
        cur = await db.execute("SELECT * FROM watchlist WHERE symbol = ?", (symbol,))
        return row_to_dict(await cur.fetchone()) or {}
    finally:
        await db.close()


@app.delete("/api/watchlist/{symbol}")
async def remove_watchlist(symbol: str) -> dict[str, bool]:
    db = await get_db()
    try:
        await db.execute("DELETE FROM watchlist WHERE symbol = ?", (symbol.upper(),))
        await db.commit()
        return {"ok": True}
    finally:
        await db.close()


# ── Trading ──────────────────────────────────────────────────────────


@app.get("/api/positions")
async def positions() -> list[dict[str, Any]]:
    try:
        return await trading.list_positions()
    except AlpacaError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e


@app.get("/api/orders")
async def orders(limit: int = Query(100, ge=1, le=500)) -> list[dict[str, Any]]:
    return await trading.list_orders(limit)


@app.get("/api/trades")
async def trades(limit: int = Query(100, ge=1, le=500)) -> list[dict[str, Any]]:
    return await trading.list_trades(limit)


@app.post("/api/orders")
async def create_order(body: OrderCreate) -> dict[str, Any]:
    try:
        return await trading.place_order(body.model_dump())
    except TradingError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except AlpacaError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e


# ── Journal ──────────────────────────────────────────────────────────


@app.get("/api/journal")
async def list_journal() -> list[dict[str, Any]]:
    db = await get_db()
    try:
        cur = await db.execute("SELECT * FROM journal ORDER BY updated_at DESC")
        rows = rows_to_list(await cur.fetchall())
        for r in rows:
            r["tags"] = parse_tags(r.get("tags"))
        return rows
    finally:
        await db.close()


@app.post("/api/journal")
async def create_journal(body: JournalCreate) -> dict[str, Any]:
    now = utcnow()
    db = await get_db()
    try:
        cur = await db.execute(
            """
            INSERT INTO journal (symbol, title, body, tags, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                body.symbol.upper() if body.symbol else None,
                body.title,
                body.body,
                json.dumps(body.tags),
                now,
                now,
            ),
        )
        await db.commit()
        cur = await db.execute("SELECT * FROM journal WHERE id = ?", (cur.lastrowid,))
        row = row_to_dict(await cur.fetchone()) or {}
        row["tags"] = parse_tags(row.get("tags"))
        return row
    finally:
        await db.close()


@app.patch("/api/journal/{entry_id}")
async def update_journal(entry_id: int, body: JournalUpdate) -> dict[str, Any]:
    db = await get_db()
    try:
        cur = await db.execute("SELECT * FROM journal WHERE id = ?", (entry_id,))
        existing = row_to_dict(await cur.fetchone())
        if not existing:
            raise HTTPException(status_code=404, detail="Not found")
        title = body.title if body.title is not None else existing["title"]
        body_text = body.body if body.body is not None else existing["body"]
        symbol = (
            body.symbol.upper()
            if body.symbol is not None
            else existing["symbol"]
        )
        tags = body.tags if body.tags is not None else parse_tags(existing.get("tags"))
        await db.execute(
            """
            UPDATE journal SET title = ?, body = ?, symbol = ?, tags = ?, updated_at = ?
            WHERE id = ?
            """,
            (title, body_text, symbol, json.dumps(tags), utcnow(), entry_id),
        )
        await db.commit()
        cur = await db.execute("SELECT * FROM journal WHERE id = ?", (entry_id,))
        row = row_to_dict(await cur.fetchone()) or {}
        row["tags"] = parse_tags(row.get("tags"))
        return row
    finally:
        await db.close()


@app.delete("/api/journal/{entry_id}")
async def delete_journal(entry_id: int) -> dict[str, bool]:
    db = await get_db()
    try:
        await db.execute("DELETE FROM journal WHERE id = ?", (entry_id,))
        await db.commit()
        return {"ok": True}
    finally:
        await db.close()


# ── Incident catalog ─────────────────────────────────────────────────


@app.get("/api/catalog/metrics")
async def catalog_metrics(include_archived: bool = False) -> list[dict[str, Any]]:
    return await catalog.list_metrics(include_archived=include_archived)


@app.post("/api/catalog/metrics")
async def catalog_create_metric(body: MetricCreate) -> dict[str, Any]:
    try:
        return await catalog.create_metric(body.model_dump())
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.patch("/api/catalog/metrics/{metric_id}")
async def catalog_update_metric(metric_id: int, body: MetricUpdate) -> dict[str, Any]:
    try:
        return await catalog.update_metric(metric_id, body.model_dump(exclude_unset=True))
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e


@app.post("/api/catalog/metrics/reorder")
async def catalog_reorder_metrics(body: MetricReorder) -> list[dict[str, Any]]:
    return await catalog.reorder_metrics(body.ordered_ids)


@app.get("/api/catalog/incidents")
async def catalog_incidents() -> list[dict[str, Any]]:
    return await catalog.list_incidents()


@app.post("/api/catalog/incidents")
async def catalog_create_incident(body: IncidentCreate) -> dict[str, Any]:
    return await catalog.create_incident(body.model_dump())


@app.get("/api/catalog/incidents/{incident_id}")
async def catalog_get_incident(incident_id: int) -> dict[str, Any]:
    item = await catalog.get_incident(incident_id)
    if not item:
        raise HTTPException(status_code=404, detail="Incident not found")
    return item


@app.patch("/api/catalog/incidents/{incident_id}")
async def catalog_update_incident(incident_id: int, body: IncidentUpdate) -> dict[str, Any]:
    try:
        return await catalog.update_incident(incident_id, body.model_dump(exclude_unset=True))
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e


@app.put("/api/catalog/incidents/{incident_id}/metrics/{metric_key}")
async def catalog_upsert_value(
    incident_id: int, metric_key: str, body: MetricValueUpsert
) -> dict[str, Any]:
    try:
        return await catalog.upsert_metric_value(
            incident_id, metric_key, body.model_dump()
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.post("/api/catalog/compare")
async def catalog_compare(body: ComparisonQuery) -> dict[str, Any]:
    return await catalog.comparison_matrix(
        incident_ids=body.incident_ids or None,
        metric_keys=body.metric_keys or None,
    )


@app.get("/api/catalog/views")
async def catalog_views() -> list[dict[str, Any]]:
    return await catalog.list_views()


@app.post("/api/catalog/views")
async def catalog_create_view(body: ComparisonViewSave) -> dict[str, Any]:
    return await catalog.save_view(body.model_dump())


@app.put("/api/catalog/views/{view_id}")
async def catalog_update_view(view_id: int, body: ComparisonViewSave) -> dict[str, Any]:
    return await catalog.save_view(body.model_dump(), view_id=view_id)


@app.get("/api/catalog/hypotheses")
async def catalog_hypotheses() -> list[dict[str, Any]]:
    return await catalog.list_hypotheses()


@app.post("/api/catalog/hypotheses")
async def catalog_create_hypothesis(body: HypothesisSave) -> dict[str, Any]:
    return await catalog.save_hypothesis(body.model_dump())


@app.put("/api/catalog/hypotheses/{hyp_id}")
async def catalog_update_hypothesis(hyp_id: int, body: HypothesisSave) -> dict[str, Any]:
    return await catalog.save_hypothesis(body.model_dump(), hyp_id=hyp_id)


@app.post("/api/catalog/hypotheses/{hyp_id}/evaluate")
async def catalog_evaluate_hypothesis(hyp_id: int) -> dict[str, Any]:
    try:
        return await catalog.evaluate_hypothesis(hyp_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e


@app.get("/api/catalog/export")
async def catalog_export(
    format: str = Query("json", pattern="^(json|csv)$"),
    incident_ids: str = "",
    metric_keys: str = "",
) -> Any:
    ids = [int(x) for x in incident_ids.split(",") if x.strip().isdigit()]
    keys = [k.strip() for k in metric_keys.split(",") if k.strip()]
    matrix = await catalog.comparison_matrix(
        incident_ids=ids or None,
        metric_keys=keys or None,
    )
    if format == "json":
        return matrix

    # CSV
    from fastapi.responses import PlainTextResponse

    header = ["incident_id", "ticker", "title"] + [m["key"] for m in matrix["metrics"]]
    lines = [",".join(header)]
    for row in matrix["rows"]:
        cells = [
            str(row["incident"]["id"]),
            row["incident"]["ticker"],
            '"' + (row["incident"]["title"] or "").replace('"', '""') + '"',
        ]
        for m in matrix["metrics"]:
            v = row["values"].get(m["key"])
            cells.append("" if v is None else str(v))
        lines.append(",".join(cells))
    return PlainTextResponse("\n".join(lines), media_type="text/csv")

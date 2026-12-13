from __future__ import annotations

from typing import Any

from . import alpaca
from .db import get_db, row_to_dict, rows_to_list, utcnow


class TradingError(Exception):
    pass


async def get_account() -> dict[str, Any]:
    db = await get_db()
    try:
        cur = await db.execute("SELECT * FROM account WHERE id = 1")
        acct = row_to_dict(await cur.fetchone())
        assert acct
        positions = await _open_positions(db)
        market_value = 0.0
        unrealized = 0.0
        for p in positions:
            mv = p["market_value"]
            market_value += mv
            unrealized += p["unrealized_pnl"]

        # For shorts, cash includes short proceeds; equity = cash + long MV - short liability
        equity = acct["cash"] + market_value
        buying_power = max(acct["cash"], 0) * 2  # simplified 2x paper margin
        return {
            **acct,
            "equity": equity,
            "market_value": market_value,
            "unrealized_pnl": unrealized,
            "buying_power": buying_power,
            "total_return": equity - 100_000,
            "total_return_pct": ((equity / 100_000) - 1) * 100 if equity else 0,
            "mode": "paper",
            "open_positions": len(positions),
        }
    finally:
        await db.close()


async def _mark_price(symbol: str) -> float:
    last = await alpaca.fetch_last_delayed_bar(symbol)
    if last and float(last.get("close") or 0) > 0:
        return float(last["close"])
    snap = await alpaca.fetch_snapshot(symbol)
    price = float(snap.get("price") or 0)
    if price <= 0:
        raise TradingError(f"No market price available for {symbol}")
    return price


async def _open_positions(db) -> list[dict[str, Any]]:
    cur = await db.execute(
        "SELECT * FROM positions WHERE status = 'open' ORDER BY opened_at DESC"
    )
    positions = rows_to_list(await cur.fetchall())
    if not positions:
        return []

    import asyncio

    async def enrich(p: dict[str, Any]) -> dict[str, Any]:
        try:
            price = await _mark_price(p["symbol"])
        except Exception:
            price = p["avg_entry"]
        qty = p["qty"]
        entry = p["avg_entry"]
        if p["side"] == "long":
            market_value = qty * price
            unrealized = (price - entry) * qty
        else:
            market_value = -qty * price
            unrealized = (entry - price) * qty
        return {
            **p,
            "mark_price": price,
            "market_value": market_value,
            "unrealized_pnl": unrealized,
            "unrealized_pnl_pct": (unrealized / (entry * qty) * 100) if entry and qty else 0,
        }

    return list(await asyncio.gather(*(enrich(p) for p in positions)))


async def list_positions() -> list[dict[str, Any]]:
    db = await get_db()
    try:
        return await _open_positions(db)
    finally:
        await db.close()


async def list_orders(limit: int = 100) -> list[dict[str, Any]]:
    db = await get_db()
    try:
        cur = await db.execute(
            "SELECT * FROM orders ORDER BY created_at DESC LIMIT ?", (limit,)
        )
        return rows_to_list(await cur.fetchall())
    finally:
        await db.close()


async def list_trades(limit: int = 100) -> list[dict[str, Any]]:
    db = await get_db()
    try:
        cur = await db.execute(
            "SELECT * FROM trades ORDER BY executed_at DESC LIMIT ?", (limit,)
        )
        return rows_to_list(await cur.fetchall())
    finally:
        await db.close()


async def place_order(payload: dict[str, Any]) -> dict[str, Any]:
    symbol = payload["symbol"].upper().strip()
    side = payload["side"]
    qty = float(payload["qty"])
    order_type = payload.get("order_type", "market")
    notes = payload.get("notes") or ""

    fill_price = payload.get("fill_price")
    if fill_price is None:
        if order_type == "limit" and payload.get("limit_price"):
            # Paper: fill limit immediately at limit (simplified)
            fill_price = float(payload["limit_price"])
        else:
            fill_price = await _mark_price(symbol)
    else:
        fill_price = float(fill_price)

    if fill_price <= 0:
        raise TradingError("Invalid fill price")

    db = await get_db()
    try:
        cur = await db.execute("SELECT * FROM account WHERE id = 1")
        acct = row_to_dict(await cur.fetchone())
        assert acct
        cash = float(acct["cash"])
        now = utcnow()

        cur = await db.execute(
            "SELECT * FROM positions WHERE symbol = ? AND status = 'open'", (symbol,)
        )
        position = row_to_dict(await cur.fetchone())

        realized = 0.0
        position_id = None

        if side == "buy":
            cost = qty * fill_price
            if cost > cash:
                raise TradingError("Insufficient buying power")
            cash -= cost
            if position and position["side"] == "long":
                new_qty = position["qty"] + qty
                avg = ((position["avg_entry"] * position["qty"]) + cost) / new_qty
                await db.execute(
                    "UPDATE positions SET qty = ?, avg_entry = ? WHERE id = ?",
                    (new_qty, avg, position["id"]),
                )
                position_id = position["id"]
            elif position and position["side"] == "short":
                raise TradingError("Close short with buy_to_cover first")
            else:
                cur = await db.execute(
                    """
                    INSERT INTO positions (symbol, side, qty, avg_entry, opened_at, status)
                    VALUES (?, 'long', ?, ?, ?, 'open')
                    """,
                    (symbol, qty, fill_price, now),
                )
                position_id = cur.lastrowid

        elif side == "sell":
            if not position or position["side"] != "long":
                raise TradingError("No long position to sell")
            if qty > position["qty"]:
                raise TradingError("Sell qty exceeds long position")
            proceeds = qty * fill_price
            realized = (fill_price - position["avg_entry"]) * qty
            cash += proceeds
            remaining = position["qty"] - qty
            if remaining <= 1e-9:
                await db.execute(
                    """
                    UPDATE positions SET qty = 0, status = 'closed', closed_at = ?,
                    realized_pnl = COALESCE(realized_pnl, 0) + ? WHERE id = ?
                    """,
                    (now, realized, position["id"]),
                )
            else:
                await db.execute(
                    """
                    UPDATE positions SET qty = ?, realized_pnl = COALESCE(realized_pnl, 0) + ?
                    WHERE id = ?
                    """,
                    (remaining, realized, position["id"]),
                )
            position_id = position["id"]

        elif side == "sell_short":
            proceeds = qty * fill_price
            # Simplified: require margin cushion = 50% of short notional
            required = proceeds * 0.5
            if cash < required:
                raise TradingError("Insufficient margin for short")
            cash += proceeds  # short sale proceeds
            if position and position["side"] == "short":
                new_qty = position["qty"] + qty
                avg = ((position["avg_entry"] * position["qty"]) + proceeds) / new_qty
                await db.execute(
                    "UPDATE positions SET qty = ?, avg_entry = ? WHERE id = ?",
                    (new_qty, avg, position["id"]),
                )
                position_id = position["id"]
            elif position and position["side"] == "long":
                raise TradingError("Close long before shorting")
            else:
                cur = await db.execute(
                    """
                    INSERT INTO positions (symbol, side, qty, avg_entry, opened_at, status)
                    VALUES (?, 'short', ?, ?, ?, 'open')
                    """,
                    (symbol, qty, fill_price, now),
                )
                position_id = cur.lastrowid

        elif side == "buy_to_cover":
            if not position or position["side"] != "short":
                raise TradingError("No short position to cover")
            if qty > position["qty"]:
                raise TradingError("Cover qty exceeds short position")
            cost = qty * fill_price
            if cost > cash:
                raise TradingError("Insufficient cash to cover short")
            cash -= cost
            realized = (position["avg_entry"] - fill_price) * qty
            remaining = position["qty"] - qty
            if remaining <= 1e-9:
                await db.execute(
                    """
                    UPDATE positions SET qty = 0, status = 'closed', closed_at = ?,
                    realized_pnl = COALESCE(realized_pnl, 0) + ? WHERE id = ?
                    """,
                    (now, realized, position["id"]),
                )
            else:
                await db.execute(
                    """
                    UPDATE positions SET qty = ?, realized_pnl = COALESCE(realized_pnl, 0) + ?
                    WHERE id = ?
                    """,
                    (remaining, realized, position["id"]),
                )
            position_id = position["id"]
        else:
            raise TradingError(f"Unknown side: {side}")

        cur = await db.execute(
            """
            INSERT INTO orders (
              symbol, side, order_type, qty, limit_price, stop_price, status,
              fill_price, filled_at, created_at, notes, position_id
            ) VALUES (?, ?, ?, ?, ?, ?, 'filled', ?, ?, ?, ?, ?)
            """,
            (
                symbol,
                side,
                order_type,
                qty,
                payload.get("limit_price"),
                payload.get("stop_price"),
                fill_price,
                now,
                now,
                notes,
                position_id,
            ),
        )
        order_id = cur.lastrowid

        await db.execute(
            """
            INSERT INTO trades (order_id, symbol, side, qty, price, pnl, executed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (order_id, symbol, side, qty, fill_price, realized, now),
        )

        # Recompute equity snapshot
        await db.execute(
            "UPDATE account SET cash = ?, equity = ?, updated_at = ? WHERE id = 1",
            (cash, cash, now),
        )
        # equity refreshed properly via get_account marks
        await db.execute(
            "INSERT INTO equity_snapshots (equity, cash, recorded_at) VALUES (?, ?, ?)",
            (cash, cash, now),
        )
        await db.commit()

        cur = await db.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        order = row_to_dict(await cur.fetchone())
        return {"order": order, "realized_pnl": realized, "cash": cash}
    finally:
        await db.close()


async def equity_history(limit: int = 200) -> list[dict[str, Any]]:
    db = await get_db()
    try:
        cur = await db.execute(
            """
            SELECT equity, cash, recorded_at FROM equity_snapshots
            ORDER BY recorded_at ASC LIMIT ?
            """,
            (limit,),
        )
        return rows_to_list(await cur.fetchall())
    finally:
        await db.close()

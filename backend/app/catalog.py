from __future__ import annotations

import ast
import json
import operator
import re
from typing import Any

from .db import get_db, row_to_dict, rows_to_list, utcnow

_FORMULA_REF = re.compile(r"\{([a-zA-Z0-9_]+)\}")

_OPS = {
    ">=": operator.ge,
    "<=": operator.le,
    ">": operator.gt,
    "<": operator.lt,
    "==": operator.eq,
    "!=": operator.ne,
}


def _loads(raw: str | None, default: Any) -> Any:
    if raw is None or raw == "":
        return default
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return default


def _metric_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        **row,
        "archived": bool(row.get("archived")),
        "options": _loads(row.get("options_json"), []),
    }


async def list_metrics(include_archived: bool = False) -> list[dict[str, Any]]:
    db = await get_db()
    try:
        if include_archived:
            cur = await db.execute(
                "SELECT * FROM metric_definitions ORDER BY sort_order ASC, id ASC"
            )
        else:
            cur = await db.execute(
                "SELECT * FROM metric_definitions WHERE archived = 0 ORDER BY sort_order ASC, id ASC"
            )
        return [_metric_row(r) for r in rows_to_list(await cur.fetchall())]
    finally:
        await db.close()


async def create_metric(payload: dict[str, Any]) -> dict[str, Any]:
    db = await get_db()
    try:
        now = utcnow()
        cur = await db.execute("SELECT COALESCE(MAX(sort_order), 0) + 10 AS n FROM metric_definitions")
        sort = payload.get("sort_order")
        if sort is None:
            sort = (await cur.fetchone())["n"]
        await db.execute(
            """
            INSERT INTO metric_definitions (
              key, name, description, value_type, unit, category, formula, source,
              options_json, sort_order, archived, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
            """,
            (
                payload["key"].strip(),
                payload["name"].strip(),
                payload.get("description") or "",
                payload["value_type"],
                payload.get("unit") or "",
                payload.get("category") or "general",
                payload.get("formula") or "",
                payload.get("source") or "",
                json.dumps(payload.get("options") or []),
                sort,
                now,
                now,
            ),
        )
        await db.commit()
        cur = await db.execute(
            "SELECT * FROM metric_definitions WHERE key = ?", (payload["key"].strip(),)
        )
        return _metric_row(row_to_dict(await cur.fetchone()) or {})
    finally:
        await db.close()


async def update_metric(metric_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    db = await get_db()
    try:
        cur = await db.execute("SELECT * FROM metric_definitions WHERE id = ?", (metric_id,))
        existing = row_to_dict(await cur.fetchone())
        if not existing:
            raise ValueError("Metric not found")
        fields = {
            "name": payload.get("name", existing["name"]),
            "description": payload.get("description", existing["description"]),
            "value_type": payload.get("value_type", existing["value_type"]),
            "unit": payload.get("unit", existing["unit"]),
            "category": payload.get("category", existing["category"]),
            "formula": payload.get("formula", existing["formula"]),
            "source": payload.get("source", existing["source"]),
            "options_json": json.dumps(
                payload["options"] if "options" in payload else _loads(existing.get("options_json"), [])
            ),
            "sort_order": payload.get("sort_order", existing["sort_order"]),
            "archived": int(payload["archived"]) if "archived" in payload else existing["archived"],
            "updated_at": utcnow(),
        }
        await db.execute(
            """
            UPDATE metric_definitions SET
              name=?, description=?, value_type=?, unit=?, category=?, formula=?, source=?,
              options_json=?, sort_order=?, archived=?, updated_at=?
            WHERE id=?
            """,
            (
                fields["name"], fields["description"], fields["value_type"], fields["unit"],
                fields["category"], fields["formula"], fields["source"], fields["options_json"],
                fields["sort_order"], fields["archived"], fields["updated_at"], metric_id,
            ),
        )
        await db.commit()
        cur = await db.execute("SELECT * FROM metric_definitions WHERE id = ?", (metric_id,))
        return _metric_row(row_to_dict(await cur.fetchone()) or {})
    finally:
        await db.close()


async def reorder_metrics(ordered_ids: list[int]) -> list[dict[str, Any]]:
    db = await get_db()
    try:
        now = utcnow()
        for i, mid in enumerate(ordered_ids):
            await db.execute(
                "UPDATE metric_definitions SET sort_order = ?, updated_at = ? WHERE id = ?",
                ((i + 1) * 10, now, mid),
            )
        await db.commit()
    finally:
        await db.close()
    return await list_metrics(include_archived=True)


def _safe_eval(expr: str) -> float | None:
    try:
        tree = ast.parse(expr, mode="eval")
        for node in ast.walk(tree):
            if isinstance(node, (
                ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Load,
                ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.Mod,
                ast.USub, ast.UAdd, ast.FloorDiv,
            )):
                continue
            return None
        val = eval(compile(tree, "<formula>", "eval"), {"__builtins__": {}}, {})
        if isinstance(val, (int, float)) and val == val:  # not NaN
            return float(val)
    except Exception:
        return None
    return None


def evaluate_calculated(formula: str, values_by_key: dict[str, Any]) -> Any | None:
    if not formula:
        return None

    def repl(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in values_by_key or values_by_key[key] is None:
            raise KeyError(key)
        v = values_by_key[key]
        if isinstance(v, bool):
            return "1" if v else "0"
        if isinstance(v, (int, float)):
            return str(v)
        raise KeyError(key)

    try:
        expr = _FORMULA_REF.sub(repl, formula)
    except KeyError:
        return None
    return _safe_eval(expr)


async def _values_map(db, incident_id: int) -> dict[str, dict[str, Any]]:
    cur = await db.execute(
        """
        SELECT v.*, m.key, m.value_type, m.formula, m.name, m.unit, m.category
        FROM incident_metric_values v
        JOIN metric_definitions m ON m.id = v.metric_id
        WHERE v.incident_id = ?
        """,
        (incident_id,),
    )
    rows = rows_to_list(await cur.fetchall())
    out: dict[str, dict[str, Any]] = {}
    raw_nums: dict[str, Any] = {}
    for r in rows:
        # SQL NULL => missing value (never coerce to 0)
        if r.get("value_json") is None:
            val = None
        else:
            val = json.loads(r["value_json"])
        entry = {
            "metric_id": r["metric_id"],
            "key": r["key"],
            "name": r["name"],
            "value_type": r["value_type"],
            "unit": r["unit"],
            "category": r["category"],
            "value": val,
            "verification_status": r["verification_status"],
            "confidence": r["confidence"],
            "source_url": r["source_url"],
            "observed_at": r["observed_at"],
            "available_at": r["available_at"],
            "notes": r["notes"],
            "calculated": False,
        }
        out[r["key"]] = entry
        raw_nums[r["key"]] = val

    # Calculated overlays (null if inputs missing — never coerce to 0)
    cur = await db.execute(
        "SELECT * FROM metric_definitions WHERE value_type = 'calculated' AND archived = 0"
    )
    for m in rows_to_list(await cur.fetchall()):
        calc = evaluate_calculated(m.get("formula") or "", raw_nums)
        existing = out.get(m["key"])
        if existing and existing["value"] is not None and not existing.get("calculated"):
            # Manual override stored — keep stored value
            continue
        out[m["key"]] = {
            "metric_id": m["id"],
            "key": m["key"],
            "name": m["name"],
            "value_type": m["value_type"],
            "unit": m["unit"],
            "category": m["category"],
            "value": calc,
            "verification_status": existing["verification_status"] if existing else ("estimate" if calc is not None else "missing"),
            "confidence": existing["confidence"] if existing else ("medium" if calc is not None else "unknown"),
            "source_url": existing["source_url"] if existing else "",
            "observed_at": existing["observed_at"] if existing else None,
            "available_at": existing["available_at"] if existing else None,
            "notes": existing["notes"] if existing else (m.get("formula") or ""),
            "calculated": True,
            "formula": m.get("formula") or "",
        }
    return out


async def list_incidents() -> list[dict[str, Any]]:
    db = await get_db()
    try:
        cur = await db.execute("SELECT * FROM incidents ORDER BY spike_start DESC, id DESC")
        items = rows_to_list(await cur.fetchall())
        for item in items:
            item["tags"] = _loads(item.pop("tags_json", "[]"), [])
        return items
    finally:
        await db.close()


async def get_incident(incident_id: int) -> dict[str, Any] | None:
    db = await get_db()
    try:
        cur = await db.execute("SELECT * FROM incidents WHERE id = ?", (incident_id,))
        item = row_to_dict(await cur.fetchone())
        if not item:
            return None
        item["tags"] = _loads(item.pop("tags_json", "[]"), [])
        item["metrics"] = await _values_map(db, incident_id)
        return item
    finally:
        await db.close()


async def create_incident(payload: dict[str, Any]) -> dict[str, Any]:
    db = await get_db()
    try:
        now = utcnow()
        cur = await db.execute(
            """
            INSERT INTO incidents (
              ticker, company_name, title, spike_start, spike_end, status, notes, tags_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["ticker"].upper().strip(),
                payload.get("company_name") or "",
                payload["title"].strip(),
                payload.get("spike_start"),
                payload.get("spike_end"),
                payload.get("status") or "draft",
                payload.get("notes") or "",
                json.dumps(payload.get("tags") or []),
                now,
                now,
            ),
        )
        incident_id = cur.lastrowid
        await db.commit()
    finally:
        await db.close()
    return await get_incident(incident_id) or {}


async def update_incident(incident_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    db = await get_db()
    try:
        cur = await db.execute("SELECT * FROM incidents WHERE id = ?", (incident_id,))
        existing = row_to_dict(await cur.fetchone())
        if not existing:
            raise ValueError("Incident not found")
        await db.execute(
            """
            UPDATE incidents SET
              ticker=?, company_name=?, title=?, spike_start=?, spike_end=?,
              status=?, notes=?, tags_json=?, updated_at=?
            WHERE id=?
            """,
            (
                (payload.get("ticker") or existing["ticker"]).upper(),
                payload.get("company_name", existing["company_name"]),
                payload.get("title", existing["title"]),
                payload.get("spike_start", existing["spike_start"]),
                payload.get("spike_end", existing["spike_end"]),
                payload.get("status", existing["status"]),
                payload.get("notes", existing["notes"]),
                json.dumps(payload["tags"] if "tags" in payload else _loads(existing.get("tags_json"), [])),
                utcnow(),
                incident_id,
            ),
        )
        await db.commit()
    finally:
        await db.close()
    return await get_incident(incident_id) or {}


async def upsert_metric_value(incident_id: int, metric_key: str, payload: dict[str, Any]) -> dict[str, Any]:
    db = await get_db()
    try:
        cur = await db.execute("SELECT id FROM metric_definitions WHERE key = ?", (metric_key,))
        metric = await cur.fetchone()
        if not metric:
            raise ValueError("Unknown metric key")
        metric_id = metric["id"]
        # Explicit null allowed — store SQL NULL for missing, JSON for values including false/0
        if "value" not in payload:
            raise ValueError("value required (may be null)")
        value = payload["value"]
        value_json = None if value is None else json.dumps(value)
        verification = payload.get("verification_status") or ("missing" if value is None else "estimate")
        confidence = payload.get("confidence") or ("unknown" if value is None else "medium")
        now = utcnow()
        await db.execute(
            """
            INSERT INTO incident_metric_values (
              incident_id, metric_id, value_json, verification_status, confidence,
              source_url, observed_at, available_at, notes, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(incident_id, metric_id) DO UPDATE SET
              value_json=excluded.value_json,
              verification_status=excluded.verification_status,
              confidence=excluded.confidence,
              source_url=excluded.source_url,
              observed_at=excluded.observed_at,
              available_at=excluded.available_at,
              notes=excluded.notes,
              updated_at=excluded.updated_at
            """,
            (
                incident_id,
                metric_id,
                value_json,
                verification,
                confidence,
                payload.get("source_url") or "",
                payload.get("observed_at"),
                payload.get("available_at"),
                payload.get("notes") or "",
                now,
            ),
        )
        await db.commit()
    finally:
        await db.close()
    incident = await get_incident(incident_id)
    assert incident
    return incident["metrics"].get(metric_key, {})


async def comparison_matrix(
    incident_ids: list[int] | None = None,
    metric_keys: list[str] | None = None,
) -> dict[str, Any]:
    metrics = await list_metrics(include_archived=False)
    if metric_keys:
        metrics = [m for m in metrics if m["key"] in metric_keys]
    incidents = await list_incidents()
    if incident_ids:
        idset = set(incident_ids)
        incidents = [i for i in incidents if i["id"] in idset]

    rows = []
    for inc in incidents:
        full = await get_incident(inc["id"])
        assert full
        cells = {}
        for m in metrics:
            mv = (full.get("metrics") or {}).get(m["key"])
            cells[m["key"]] = None if not mv else mv.get("value")
        rows.append({
            "incident": {k: full[k] for k in ("id", "ticker", "company_name", "title", "status", "spike_start", "spike_end")},
            "values": cells,
            "meta": {
                k: {
                    "verification_status": (full["metrics"].get(k) or {}).get("verification_status"),
                    "confidence": (full["metrics"].get(k) or {}).get("confidence"),
                    "available_at": (full["metrics"].get(k) or {}).get("available_at"),
                }
                for k in cells
            },
        })
    return {"metrics": metrics, "rows": rows}


async def list_views() -> list[dict[str, Any]]:
    db = await get_db()
    try:
        cur = await db.execute("SELECT * FROM comparison_views ORDER BY updated_at DESC")
        views = rows_to_list(await cur.fetchall())
        for v in views:
            v["metric_keys"] = _loads(v.pop("metric_keys_json"), [])
            v["incident_ids"] = _loads(v.pop("incident_ids_json"), [])
            v["sort"] = _loads(v.pop("sort_json"), {})
            v["filters"] = _loads(v.pop("filters_json"), {})
        return views
    finally:
        await db.close()


async def save_view(payload: dict[str, Any], view_id: int | None = None) -> dict[str, Any]:
    db = await get_db()
    try:
        now = utcnow()
        if view_id:
            await db.execute(
                """
                UPDATE comparison_views SET
                  name=?, metric_keys_json=?, incident_ids_json=?, sort_json=?, filters_json=?, group_by=?, updated_at=?
                WHERE id=?
                """,
                (
                    payload["name"],
                    json.dumps(payload.get("metric_keys") or []),
                    json.dumps(payload.get("incident_ids") or []),
                    json.dumps(payload.get("sort") or {}),
                    json.dumps(payload.get("filters") or {}),
                    payload.get("group_by") or "",
                    now,
                    view_id,
                ),
            )
        else:
            cur = await db.execute(
                """
                INSERT INTO comparison_views (
                  name, metric_keys_json, incident_ids_json, sort_json, filters_json, group_by, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload["name"],
                    json.dumps(payload.get("metric_keys") or []),
                    json.dumps(payload.get("incident_ids") or []),
                    json.dumps(payload.get("sort") or {}),
                    json.dumps(payload.get("filters") or {}),
                    payload.get("group_by") or "",
                    now,
                    now,
                ),
            )
            view_id = cur.lastrowid
        await db.commit()
        cur = await db.execute("SELECT * FROM comparison_views WHERE id = ?", (view_id,))
        v = row_to_dict(await cur.fetchone()) or {}
        v["metric_keys"] = _loads(v.pop("metric_keys_json"), [])
        v["incident_ids"] = _loads(v.pop("incident_ids_json"), [])
        v["sort"] = _loads(v.pop("sort_json"), {})
        v["filters"] = _loads(v.pop("filters_json"), {})
        return v
    finally:
        await db.close()


async def list_hypotheses() -> list[dict[str, Any]]:
    db = await get_db()
    try:
        cur = await db.execute("SELECT * FROM hypotheses ORDER BY updated_at DESC")
        items = rows_to_list(await cur.fetchall())
        for h in items:
            h["metric_keys"] = _loads(h.pop("metric_keys_json"), [])
            h["conditions"] = _loads(h.pop("conditions_json"), [])
            h["evaluation"] = _loads(h.pop("evaluation_json"), {})
        return items
    finally:
        await db.close()


async def save_hypothesis(payload: dict[str, Any], hyp_id: int | None = None) -> dict[str, Any]:
    db = await get_db()
    try:
        now = utcnow()
        if hyp_id:
            await db.execute(
                """
                UPDATE hypotheses SET
                  title=?, body=?, metric_keys_json=?, conditions_json=?, analysis_mode=?, updated_at=?
                WHERE id=?
                """,
                (
                    payload["title"],
                    payload.get("body") or "",
                    json.dumps(payload.get("metric_keys") or []),
                    json.dumps(payload.get("conditions") or []),
                    payload.get("analysis_mode") or "retrospective",
                    now,
                    hyp_id,
                ),
            )
        else:
            cur = await db.execute(
                """
                INSERT INTO hypotheses (
                  title, body, metric_keys_json, conditions_json, analysis_mode, evaluation_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, '{}', ?, ?)
                """,
                (
                    payload["title"],
                    payload.get("body") or "",
                    json.dumps(payload.get("metric_keys") or []),
                    json.dumps(payload.get("conditions") or []),
                    payload.get("analysis_mode") or "retrospective",
                    now,
                    now,
                ),
            )
            hyp_id = cur.lastrowid
        await db.commit()
    finally:
        await db.close()
    items = await list_hypotheses()
    return next(h for h in items if h["id"] == hyp_id)


def _match_condition(value: Any, op: str, expected: Any) -> bool:
    if value is None:
        return False
    if op == "in":
        return value in (expected or [])
    fn = _OPS.get(op)
    if not fn:
        return False
    try:
        return bool(fn(value, expected))
    except Exception:
        return False


async def evaluate_hypothesis(hyp_id: int) -> dict[str, Any]:
    hyps = await list_hypotheses()
    hyp = next((h for h in hyps if h["id"] == hyp_id), None)
    if not hyp:
        raise ValueError("Hypothesis not found")

    matrix = await comparison_matrix()
    return_key = "paper_unrealized_return_pct"
    for candidate in ("return_3d_pct", "return_5d_pct", "paper_unrealized_return_pct", "drawdown_from_peak_pct"):
        if any(candidate == m["key"] for m in matrix["metrics"]):
            # prefer explicit return metrics when present in conditions/metrics
            pass
    if hyp.get("metric_keys"):
        for k in hyp["metric_keys"]:
            if k.startswith("return_") or k.endswith("_return_pct"):
                return_key = k
                break

    qualifying = []
    for row in matrix["rows"]:
        ok = True
        for cond in hyp.get("conditions") or []:
            key = cond.get("metric_key")
            if not _match_condition(row["values"].get(key), cond.get("op", "=="), cond.get("value")):
                ok = False
                break
            # Look-ahead guard: if available_at missing on required fact metrics, flag
        if ok:
            qualifying.append(row)

    returns = []
    maes = []
    for row in qualifying:
        r = row["values"].get(return_key)
        if isinstance(r, (int, float)):
            returns.append(float(r))
        mae = row["values"].get("paper_mae_pct")
        if isinstance(mae, (int, float)):
            maes.append(float(mae))

    wins = [r for r in returns if r > 0]
    evaluation = {
        "analysis_mode": hyp.get("analysis_mode"),
        "look_ahead_warning": (
            "Retrospective evaluation only. Metrics without available_at are not out-of-sample safe."
            if hyp.get("analysis_mode") != "out_of_sample"
            else "Out-of-sample mode: ensure available_at precedes decision timestamp before relying on results."
        ),
        "qualifying_count": len(qualifying),
        "return_metric": return_key,
        "avg_return": (sum(returns) / len(returns)) if returns else None,
        "median_return": (sorted(returns)[len(returns) // 2] if returns else None),
        "win_rate": (len(wins) / len(returns)) if returns else None,
        "max_adverse_excursion": min(maes) if maes else None,
        "worst_case_return": min(returns) if returns else None,
        "incident_ids": [r["incident"]["id"] for r in qualifying],
        "evaluated_at": utcnow(),
    }

    db = await get_db()
    try:
        await db.execute(
            "UPDATE hypotheses SET evaluation_json = ?, updated_at = ? WHERE id = ?",
            (json.dumps(evaluation), utcnow(), hyp_id),
        )
        await db.commit()
    finally:
        await db.close()

    hyp["evaluation"] = evaluation
    return hyp

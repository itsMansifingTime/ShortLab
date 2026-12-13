"""Default metric catalog + FAMI Dec 8–11 2026 case study seed."""

from __future__ import annotations

import json
from typing import Any

# (key, name, description, value_type, unit, category, formula, source, options, sort)
DEFAULT_METRICS: list[tuple] = [
    # Company fundamentals
    ("ticker", "Ticker", "Exchange ticker symbol", "text", "", "fundamentals", "", "listing", [], 10),
    ("company_name", "Company name", "Legal / trading name", "text", "", "fundamentals", "", "listing", [], 20),
    ("industry", "Industry", "Primary industry / sector", "text", "", "fundamentals", "", "filings", [], 30),
    ("country", "Country of incorporation", "Jurisdiction of incorporation", "text", "", "fundamentals", "", "filings", [], 40),
    ("market_cap_pre_spike", "Market cap pre-spike", "Market capitalization before the spike window", "currency", "USD", "fundamentals", "", "market data", [], 50),
    ("revenue", "Revenue", "Most recent reported revenue", "currency", "USD", "fundamentals", "", "filings", [], 60),
    ("profitable", "Profitable", "Recently profitable (GAAP)", "boolean", "", "fundamentals", "", "filings", [], 70),
    ("cash_reserves", "Cash reserves", "Cash and equivalents", "currency", "USD", "fundamentals", "", "filings", [], 80),
    ("outstanding_debt", "Outstanding debt", "Total interest-bearing debt", "currency", "USD", "fundamentals", "", "filings", [], 90),
    ("dilution_history", "Dilution history", "Material dilution events summary", "text", "", "fundamentals", "", "filings", [], 100),
    ("reverse_split_history", "Reverse split history", "Recent reverse stock splits", "text", "", "fundamentals", "", "filings", [], 110),
    ("nasdaq_compliance", "Nasdaq compliance", "Listing / compliance status", "select", "", "fundamentals", "", "exchange",
     ["compliant", "deficiency", "hearing", "delisted", "unknown"], 120),
    # Ownership
    ("shares_outstanding", "Shares outstanding", "Basic shares outstanding", "number", "shares", "ownership", "", "filings", [], 200),
    ("public_float", "Public float", "Estimated public float shares", "number", "shares", "ownership", "", "filings", [], 210),
    ("float_pct", "Float %", "Float as % of shares outstanding", "percent", "%", "ownership", "", "calculated/filings", [], 220),
    ("insider_ownership_pct", "Insider ownership", "Insider ownership percentage", "percent", "%", "ownership", "", "filings", [], 230),
    ("institutional_ownership_pct", "Institutional ownership", "Institutional ownership percentage", "percent", "%", "ownership", "", "13F/filings", [], 240),
    ("major_shareholders", "Major shareholders", "Notable holders", "text", "", "ownership", "", "filings", [], 250),
    ("management_voting_power_pct", "Management voting power", "Management/control voting power", "percent", "%", "ownership", "", "filings", [], 260),
    ("short_interest_pct", "Short interest", "Short interest as % of float", "percent", "%", "ownership", "", "exchange/broker", [], 270),
    ("borrow_fee_pct", "Borrowing fee", "Indicative annualized borrow fee", "percent", "%", "ownership", "", "broker", [], 280),
    ("shares_available_to_borrow", "Shares available to borrow", "Locate / availability", "number", "shares", "ownership", "", "broker", [], 290),
    # Price / volume
    ("baseline_price", "Pre-spike baseline price", "Reference price before spike", "currency", "USD", "price_volume", "", "market data", [], 300),
    ("peak_intraday", "Peak intraday price", "Highest trade in spike window", "currency", "USD", "price_volume", "", "market data", [], 310),
    ("peak_close", "Peak closing price", "Highest official session close in window", "currency", "USD", "price_volume", "", "market data", [], 320),
    ("pct_appreciation", "Percentage appreciation", "Peak close vs baseline", "percent", "%", "price_volume",
     "({peak_close} / {baseline_price} - 1) * 100", "calculated", [], 330),
    ("relative_volume", "Relative volume", "Spike-day volume / average volume", "number", "x", "price_volume", "", "market data", [], 340),
    ("float_turnover", "Float turnover", "Shares traded / float during spike", "number", "x", "price_volume", "", "market data", [], 350),
    ("halt_count", "Trading halts", "Number of trading halts in window", "number", "halts", "price_volume", "", "exchange", [], 360),
    ("time_to_peak_hours", "Time to peak", "Hours from baseline to peak", "duration", "hours", "price_volume", "", "market data", [], 370),
    ("time_to_collapse_hours", "Time to collapse", "Hours from peak to post-spike trough (window)", "duration", "hours", "price_volume", "", "market data", [], 380),
    ("drawdown_from_peak_pct", "Drawdown from peak", "Decline from peak to observed trough", "percent", "%", "price_volume", "", "market data", [], 390),
    ("return_1d_pct", "Return +1d", "Return 1 trading day after peak close ref", "percent", "%", "price_volume", "", "market data", [], 400),
    ("return_3d_pct", "Return +3d", "Return 3 trading days after peak close ref", "percent", "%", "price_volume", "", "market data", [], 410),
    ("return_5d_pct", "Return +5d", "Return 5 trading days after peak close ref", "percent", "%", "price_volume", "", "market data", [], 420),
    ("return_10d_pct", "Return +10d", "Return 10 trading days after peak close ref", "percent", "%", "price_volume", "", "market data", [], 430),
    ("return_30d_pct", "Return +30d", "Return 30 trading days after peak close ref", "percent", "%", "price_volume", "", "market data", [], 440),
    # Catalyst
    ("announcement_datetime", "Announcement date/time", "Primary catalyst timestamp (ET/UTC ISO)", "date", "", "catalyst", "", "PR/SEC", [], 500),
    ("catalyst_category", "Catalyst category", "Primary catalyst type", "select", "", "catalyst", "", "research",
     ["contract","earnings","financing","regulatory","mna","social","rumor","other","unknown"], 510),
    ("spike_preceded_announcement", "Spike preceded announcement", "Price ran before public announcement", "boolean", "", "catalyst", "", "research", [], 520),
    ("announcement_financial_significance", "Financial significance", "Materiality assessment", "select", "", "catalyst", "", "research",
     ["immaterial","modest","material","transformational","unknown"], 530),
    ("social_media_attention", "Social media attention", "Attention level during spike", "select", "", "catalyst", "", "research",
     ["none","low","moderate","high","extreme","unknown"], 540),
    ("manipulation_assessment", "Manipulation assessment", "Do NOT auto-confirm manipulation", "select", "", "catalyst", "", "research",
     ["no_evidence","suspected_unconfirmed","under_review","documented_enforcement","unknown"], 550),
    ("alternative_explanations", "Alternative explanations", "Non-manipulation explanations", "text", "", "catalyst", "", "research", [], 560),
    # Paper trading
    ("paper_entry_price", "Paper entry price", "Simulated short entry", "currency", "USD", "paper_trading", "", "ShortLab", [], 600),
    ("paper_exit_price", "Paper exit / mark", "Exit or latest observed mark", "currency", "USD", "paper_trading", "", "ShortLab", [], 610),
    ("paper_position_size", "Position size", "Share quantity in paper short", "number", "shares", "paper_trading", "", "ShortLab", [], 620),
    ("paper_realized_return_pct", "Realized return", "Closed paper P&L %", "percent", "%", "paper_trading", "", "ShortLab", [], 630),
    ("paper_unrealized_return_pct", "Unrealized return", "Open mark P&L % on short", "percent", "%", "paper_trading",
     "({paper_entry_price} - {paper_exit_price}) / {paper_entry_price} * 100", "calculated", [], 640),
    ("paper_mae_pct", "Max adverse excursion", "Worst mark vs entry while open", "percent", "%", "paper_trading", "", "ShortLab", [], 650),
    ("paper_mfe_pct", "Max favorable excursion", "Best mark vs entry while open", "percent", "%", "paper_trading", "", "ShortLab", [], 660),
    ("paper_borrow_cost_est", "Est. borrowing cost", "Estimated borrow cost for hold", "currency", "USD", "paper_trading", "", "estimate", [], 670),
]


def _val(
    key: str,
    value: Any,
    verification: str = "estimate",
    confidence: str = "medium",
    source_url: str = "",
    observed_at: str | None = None,
    available_at: str | None = None,
    notes: str = "",
) -> dict[str, Any]:
    return {
        "key": key,
        "value": value,
        "verification_status": verification if value is not None else "missing",
        "confidence": confidence if value is not None else "unknown",
        "source_url": source_url,
        "observed_at": observed_at,
        "available_at": available_at,
        "notes": notes,
    }


# FAMI Dec 8–11 2026 — preliminary research case. Many fields remain null/estimate.
FAMI_INCIDENT = {
    "ticker": "FAMI",
    "company_name": "Farmmi Inc.",
    "title": "FAMI Dec 8-11 2026 speculative spike and collapse",
    "spike_start": "2026-12-08T14:30:00+00:00",
    "spike_end": "2026-12-11T21:00:00+00:00",
    "status": "research",
    "notes": (
        "Case study for ShortLab incident catalog. Extreme multi-day move with "
        "construction-materials logistics PR on Dec 9. Official session close near "
        "$2.25 reported by consolidated sources; after-hours / overnight prints "
        "retraced toward ~$0.22-$0.38. Free Alpaca IEX prints diverged from SIP. "
        "Do not treat as confirmed manipulation."
    ),
    "tags": ["nano_cap", "china_adr", "news_spike", "paper_short"],
    "values": [
        _val("ticker", "FAMI", "confirmed", "high", notes="NASDAQ listing"),
        _val("company_name", "Farmmi Inc.", "confirmed", "high"),
        _val("industry", "Packaged Foods / Consumer Staples", "estimate", "medium",
             notes="Sector tags vary by data vendor"),
        _val("country", "Cayman Islands / China ops", "estimate", "medium",
             notes="Verify from latest 20-F before marking confirmed"),
        _val("market_cap_pre_spike", None, "missing", notes="Leave null until verified pre-spike shares×price"),
        _val("revenue", None, "missing"),
        _val("profitable", None, "missing"),
        _val("cash_reserves", None, "missing"),
        _val("outstanding_debt", None, "missing"),
        _val("dilution_history", None, "missing", notes="Check ATM / offerings in EDGAR"),
        _val("reverse_split_history", None, "missing"),
        _val("nasdaq_compliance", "unknown", "hypothesis", "low"),
        _val("shares_outstanding", None, "missing"),
        _val("public_float", None, "missing"),
        _val("float_pct", None, "missing"),
        _val("insider_ownership_pct", None, "missing"),
        _val("institutional_ownership_pct", None, "missing"),
        _val("major_shareholders", None, "missing"),
        _val("management_voting_power_pct", None, "missing"),
        _val("short_interest_pct", None, "missing"),
        _val("borrow_fee_pct", None, "missing"),
        _val("shares_available_to_borrow", None, "missing"),
        _val(
            "baseline_price", 0.10, "estimate", "medium",
            source_url="https://stockanalysis.com/stocks/fami/history/",
            observed_at="2026-12-08",
            notes="Dec 8 open ~$0.10 (prior session context); treat as estimate until SIP daily confirmed",
        ),
        _val(
            "peak_intraday", 2.25, "estimate", "medium",
            source_url="https://stockanalysis.com/stocks/fami/history/",
            observed_at="2026-12-09",
            notes="Reported high/close region ~$2.25 on Dec 9; confirm with SIP tape",
        ),
        _val(
            "peak_close", 2.25, "estimate", "medium",
            source_url="https://stockanalysis.com/stocks/fami/history/",
            observed_at="2026-12-09T21:00:00+00:00",
            available_at="2026-12-09T21:00:00+00:00",
            notes="Reported official close ~$2.25; Alpaca free IEX day close differed",
        ),
        _val("pct_appreciation", None, "missing", notes="Prefer calculated from confirmed peak/baseline"),
        _val(
            "relative_volume", 18.0, "estimate", "low",
            notes="Vendor reports ~18× average on Dec 9 — unverified",
        ),
        _val("float_turnover", None, "missing"),
        _val("halt_count", None, "missing"),
        _val("time_to_peak_hours", None, "missing"),
        _val(
            "time_to_collapse_hours", 6.0, "estimate", "low",
            notes="AH/overnight retrace hours after Dec 9 close — approximate",
        ),
        _val(
            "drawdown_from_peak_pct", -90.2, "estimate", "medium",
            notes="From ~$2.25 peak toward ~$0.22 observed mark (2.25→0.22)",
        ),
        _val("return_1d_pct", None, "missing"),
        _val("return_3d_pct", None, "missing"),
        _val("return_5d_pct", None, "missing"),
        _val("return_10d_pct", None, "missing"),
        _val("return_30d_pct", None, "missing"),
        _val(
            "announcement_datetime", "2026-12-09",
            "estimate", "medium",
            notes="Construction materials delivery / logistics PR dated Dec 9 2026",
        ),
        _val("catalyst_category", "contract", "estimate", "medium"),
        _val(
            "spike_preceded_announcement", True, "hypothesis", "low",
            notes="Dec 8 already large; Dec 9 continued — verify timestamps vs PR wire",
        ),
        _val("announcement_financial_significance", "unknown", "hypothesis", "low"),
        _val("social_media_attention", "unknown", "missing"),
        _val(
            "manipulation_assessment", "no_evidence", "hypothesis", "medium",
            notes="Default: no confirmed manipulation. Suspected≠documented.",
        ),
        _val(
            "alternative_explanations",
            "Thin float dynamics; news-driven speculative chase; AH liquidity vacuum; feed discrepancies (IEX vs SIP).",
            "hypothesis", "medium",
        ),
        _val(
            "paper_entry_price", 0.40, "confirmed", "high",
            observed_at="2026-12-09",
            notes="Paper short entry recorded in ShortLab research ($0.40)",
        ),
        _val(
            "paper_exit_price", 0.22, "estimate", "medium",
            observed_at="2026-12-11",
            notes="Observed subsequent mark ~$0.22 (not a confirmed official close)",
        ),
        _val("paper_position_size", None, "missing"),
        _val("paper_realized_return_pct", None, "missing", notes="Position still research mark, not closed"),
        _val(
            "paper_unrealized_return_pct", 45.0, "estimate", "high",
            notes="Gross unrealized on short: (0.40-0.22)/0.40 = 45%. Excludes borrow.",
        ),
        _val("paper_mae_pct", None, "missing", notes="Peak adverse while short was toward $2.25 if held through spike"),
        _val("paper_mfe_pct", 45.0, "estimate", "medium", notes="Favorable mark at $0.22 vs $0.40 entry"),
        _val("paper_borrow_cost_est", None, "missing"),
    ],
}


async def seed_catalog(db) -> None:
    from .db import utcnow

    now = utcnow()
    cur = await db.execute("SELECT COUNT(*) AS c FROM metric_definitions")
    row = await cur.fetchone()
    if row and row["c"] == 0:
        for i, m in enumerate(DEFAULT_METRICS):
            key, name, desc, vtype, unit, cat, formula, source, options, sort = m
            await db.execute(
                """
                INSERT INTO metric_definitions (
                  key, name, description, value_type, unit, category, formula, source,
                  options_json, sort_order, archived, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    key, name, desc, vtype, unit, cat, formula, source,
                    json.dumps(options), sort if sort else i * 10, now, now,
                ),
            )

    # Ensure any newly added default keys exist (idempotent upsert by key)
    for m in DEFAULT_METRICS:
        key, name, desc, vtype, unit, cat, formula, source, options, sort = m
        cur = await db.execute("SELECT id FROM metric_definitions WHERE key = ?", (key,))
        if await cur.fetchone():
            continue
        await db.execute(
            """
            INSERT INTO metric_definitions (
              key, name, description, value_type, unit, category, formula, source,
              options_json, sort_order, archived, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
            """,
            (key, name, desc, vtype, unit, cat, formula, source, json.dumps(options), sort, now, now),
        )

    cur = await db.execute(
        "SELECT id FROM incidents WHERE ticker = ? AND title = ?",
        (FAMI_INCIDENT["ticker"], FAMI_INCIDENT["title"]),
    )
    existing = await cur.fetchone()
    if existing:
        await db.commit()
        return

    cur = await db.execute(
        """
        INSERT INTO incidents (
          ticker, company_name, title, spike_start, spike_end, status, notes, tags_json, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            FAMI_INCIDENT["ticker"],
            FAMI_INCIDENT["company_name"],
            FAMI_INCIDENT["title"],
            FAMI_INCIDENT["spike_start"],
            FAMI_INCIDENT["spike_end"],
            FAMI_INCIDENT["status"],
            FAMI_INCIDENT["notes"],
            json.dumps(FAMI_INCIDENT["tags"]),
            now,
            now,
        ),
    )
    incident_id = cur.lastrowid

    cur = await db.execute("SELECT id, key FROM metric_definitions")
    key_to_id = {r["key"]: r["id"] for r in await cur.fetchall()}

    for item in FAMI_INCIDENT["values"]:
        mid = key_to_id.get(item["key"])
        if not mid:
            continue
        val = item["value"]
        value_json = None if val is None else json.dumps(val)
        await db.execute(
            """
            INSERT INTO incident_metric_values (
              incident_id, metric_id, value_json, verification_status, confidence,
              source_url, observed_at, available_at, notes, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                incident_id,
                mid,
                value_json,
                item["verification_status"],
                item["confidence"],
                item.get("source_url") or "",
                item.get("observed_at"),
                item.get("available_at"),
                item.get("notes") or "",
                now,
            ),
        )

    # Default comparison view
    cur = await db.execute("SELECT COUNT(*) AS c FROM comparison_views")
    if (await cur.fetchone())["c"] == 0:
        await db.execute(
            """
            INSERT INTO comparison_views (
              name, metric_keys_json, incident_ids_json, sort_json, filters_json, group_by, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "Default spike compare",
                json.dumps([
                    "ticker", "baseline_price", "peak_close", "pct_appreciation",
                    "drawdown_from_peak_pct", "paper_entry_price", "paper_exit_price",
                    "paper_unrealized_return_pct", "catalyst_category", "manipulation_assessment",
                ]),
                json.dumps([incident_id]),
                json.dumps({"key": "paper_unrealized_return_pct", "dir": "desc"}),
                json.dumps({}),
                "",
                now,
                now,
            ),
        )

    # Sample hypothesis
    cur = await db.execute("SELECT COUNT(*) AS c FROM hypotheses")
    if (await cur.fetchone())["c"] == 0:
        await db.execute(
            """
            INSERT INTO hypotheses (
              title, body, metric_keys_json, conditions_json, analysis_mode, evaluation_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "Thin-float news spikes mean-revert within 3 sessions",
                "Retrospective working hypothesis only. Requires out-of-sample incidents before trading conclusions.",
                json.dumps(["float_pct", "relative_volume", "return_3d_pct", "catalyst_category"]),
                json.dumps([
                    {"metric_key": "relative_volume", "op": ">=", "value": 10},
                    {"metric_key": "catalyst_category", "op": "in", "value": ["contract", "rumor", "social"]},
                ]),
                "retrospective",
                json.dumps({}),
                now,
                now,
            ),
        )

    await db.commit()

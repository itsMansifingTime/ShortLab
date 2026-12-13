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


# Bump when seed content must refresh once; later startups only fill missing gaps
# so user edits via the API are preserved.
FAMI_SEED_REVISION = "fami-sources-v2"

# FAMI Dec 8–11 2026 — research case with sourced fundamentals + OHLC.
# Primary sources: FY2025 Form 20-F, Mar 2026 interim, PR Newswire Dec 9 2026,
# StockAnalysis daily OHLC / statistics (S&P Global).
FAMI_INCIDENT = {
    "ticker": "FAMI",
    "company_name": "Farmmi Inc.",
    "title": "FAMI Dec 8-11 2026 speculative spike and collapse",
    "spike_start": "2026-12-08T14:30:00+00:00",
    "spike_end": "2026-12-11T21:00:00+00:00",
    "status": "research",
    "notes": (
        "Case study for ShortLab incident catalog. Dec 8 session already +273% "
        "(close $0.38) before the Dec 9 04:00 ET PRNewswire logistics deal; "
        "Dec 9 official high/close $2.25 (+494% day), then Dec 10 close $0.28 "
        "(-88%) and Dec 11 close $0.23. Do not treat as confirmed manipulation."
    ),
    "tags": ["nano_cap", "china_adr", "news_spike", "paper_short", "heavy_dilution"],
    "values": [
        _val("ticker", "FAMI", "confirmed", "high",
             source_url="https://www.sec.gov/Archives/edgar/data/1701261/000147793226000727/fami_20f.htm",
             notes="NASDAQ Capital Market Class A Ordinary Shares"),
        _val("company_name", "Farmmi Inc.", "confirmed", "high",
             source_url="https://www.sec.gov/Archives/edgar/data/1701261/000147793226000727/fami_20f.htm"),
        _val("industry", "Packaged Foods / agricultural products + U.S. logistics", "confirmed", "high",
             source_url="https://stockanalysis.com/stocks/fami/",
             notes="20-F: edible fungi / ag trading; U.S. subsidiaries do warehousing/logistics"),
        _val("country", "Cayman Islands (ops PRC / U.S. / Canada)", "confirmed", "high",
             source_url="https://www.sec.gov/Archives/edgar/data/1701261/000147793226000727/fami_20f.htm",
             notes="Exempted Cayman company; principal executive office Lishui, Zhejiang, PRC"),
        _val(
            "market_cap_pre_spike", 2_244_755, "estimate", "medium",
            source_url="https://stockanalysis.com/stocks/fami/statistics/",
            observed_at="2026-12-07",
            notes="22,447,548 shares out × Dec 7 close $0.10 (StockAnalysis). Share count is vendor current figure.",
        ),
        _val(
            "revenue", 27_971_360, "confirmed", "high",
            source_url="https://www.sec.gov/Archives/edgar/data/1701261/000147793226000727/fami_20f.htm",
            observed_at="2025-09-30",
            available_at="2026-02-10",
            notes="FY2025 ended Sep 30, 2025 total revenues $27.97M (down from $64.13M FY2024)",
        ),
        _val(
            "profitable", False, "confirmed", "high",
            source_url="https://www.sec.gov/Archives/edgar/data/1701261/000147793226000727/fami_20f.htm",
            observed_at="2025-09-30",
            notes="FY2025 net loss $(53.39)M",
        ),
        _val(
            "cash_reserves", 249_252, "confirmed", "high",
            source_url="https://www.sec.gov/Archives/edgar/data/1701261/000147793226005284/fami_ex991.htm",
            observed_at="2026-03-31",
            notes="Cash and restricted cash $249,252 at Mar 31 2026 (unaudited). Sep 30 2025 was $804,098.",
        ),
        _val(
            "outstanding_debt", 16_690_000, "estimate", "medium",
            source_url="https://stockanalysis.com/stocks/fami/statistics/",
            notes="StockAnalysis total debt ~$16.69M. FY2025 20-F text: promissory notes $2.5M + long-term loan $1.8M at Sep 30 2025 — use vendor total for current picture.",
        ),
        _val(
            "dilution_history",
            "Shares outstanding +708% YoY (StockAnalysis). Sep 30 2025: 5,481,874 ordinary shares (20-F). "
            "Feb 6 2026: 13,811,335 Class A + 3,873 Class B. Jun 26 2026: 30,434,077 Class A (424B5). "
            "Jun 29–30 2026: ~$3.0M underwritten public offering (PR). Current vendor shares out ~22.45M.",
            "confirmed", "high",
            source_url="https://www.sec.gov/Archives/edgar/data/1701261/000147793226004094/fami_424b5.htm",
        ),
        _val(
            "reverse_split_history", "Mar 17, 2025 reverse split 1-for-12 (StockAnalysis / S&P Global)",
            "confirmed", "high",
            source_url="https://stockanalysis.com/stocks/fami/statistics/",
            observed_at="2025-03-17",
        ),
        _val(
            "nasdaq_compliance", "deficiency", "confirmed", "high",
            source_url="https://www.prnewswire.com/news-releases/farmmi-receives-nasdaq-notification-regarding-minimum-bid-requirements-302527123.html",
            observed_at="2026-08-11",
            available_at="2026-08-12",
            notes="Nasdaq minimum bid price deficiency letter dated Aug 11 2026 (PR Aug 12). Prior regain of compliance Apr 2025.",
        ),
        _val(
            "shares_outstanding", 22_447_548, "estimate", "medium",
            source_url="https://stockanalysis.com/stocks/fami/statistics/",
            notes="Vendor current share class outstanding. Jun 26 2026 424B5 showed 30,434,077 Class A — reconcile before marking confirmed.",
        ),
        _val(
            "public_float", 13_929_341, "estimate", "medium",
            source_url="https://stockanalysis.com/stocks/fami/statistics/",
            notes="StockAnalysis float 13.93M",
        ),
        _val(
            "float_pct", 62.05, "estimate", "medium",
            source_url="https://stockanalysis.com/stocks/fami/statistics/",
            notes="13,929,341 / 22,447,548",
        ),
        _val(
            "insider_ownership_pct", 21.46, "estimate", "medium",
            source_url="https://stockanalysis.com/stocks/fami/statistics/",
            notes="Vendor 'Owned by Insiders'. FY2025 20-F beneficial ownership table (Feb 6 2026) showed officers/directors ~0.03% / 0.14% voting — structure changed with later issuances.",
        ),
        _val(
            "institutional_ownership_pct", 6.95, "estimate", "medium",
            source_url="https://stockanalysis.com/stocks/fami/statistics/",
        ),
        _val(
            "major_shareholders",
            "As of Feb 6 2026 20-F (≥5%): Alera Capital 1.00M (7.24%), Bravell Partners 1.00M (7.24%), "
            "Cavora Holdings 1.00M (7.24%), Vanta Capital 0.98M (7.09%), UFIST Trading 0.83M (6.03%). "
            "CEO Yefang Zhang: 82 Class A + 3,873 Class B.",
            "confirmed", "high",
            source_url="https://www.sec.gov/Archives/edgar/data/1701261/000147793226000727/fami_20f.htm",
            observed_at="2026-02-06",
        ),
        _val(
            "management_voting_power_pct", 0.14, "confirmed", "high",
            source_url="https://www.sec.gov/Archives/edgar/data/1701261/000147793226000727/fami_20f.htm",
            observed_at="2026-02-06",
            notes="All directors/executives aggregate voting power 0.14% in Feb 6 2026 20-F table",
        ),
        _val(
            "short_interest_pct", 8.26, "estimate", "medium",
            source_url="https://stockanalysis.com/stocks/fami/statistics/",
            notes="Short interest 1,151,736 / float 13,929,341 ≈ 8.26% of float. Vendor also shows 3.08% of shares out.",
        ),
        _val("borrow_fee_pct", None, "missing", notes="Broker locate / HTB fee — fill from broker UI"),
        _val("shares_available_to_borrow", None, "missing", notes="Broker locate — fill from broker UI"),
        _val(
            "baseline_price", 0.10, "confirmed", "high",
            source_url="https://stockanalysis.com/stocks/fami/history/",
            observed_at="2026-12-07",
            available_at="2026-12-07T21:00:00+00:00",
            notes="Dec 7 2026 close $0.10 (also Dec 8 open $0.10)",
        ),
        _val(
            "peak_intraday", 2.25, "confirmed", "high",
            source_url="https://stockanalysis.com/stocks/fami/history/",
            observed_at="2026-12-09",
            notes="Dec 9 high $2.25",
        ),
        _val(
            "peak_close", 2.25, "confirmed", "high",
            source_url="https://stockanalysis.com/stocks/fami/history/",
            observed_at="2026-12-09T21:00:00+00:00",
            available_at="2026-12-09T21:00:00+00:00",
            notes="Dec 9 close $2.25 (+493.51% day). Alpaca free IEX day bars can diverge from consolidated.",
        ),
        _val(
            "pct_appreciation", 2150.0, "confirmed", "high",
            source_url="https://stockanalysis.com/stocks/fami/history/",
            notes="(2.25 / 0.10 - 1) × 100 from Dec 7 close to Dec 9 close",
        ),
        _val(
            "relative_volume", 132.4, "estimate", "medium",
            source_url="https://stockanalysis.com/stocks/fami/history/",
            observed_at="2026-12-09",
            notes="Dec 9 volume 300,966,678 ÷ mean Dec 1–7 volume excl. Dec 8 (~2.274M) ≈ 132×. 20-day avg is contaminated by the spike.",
        ),
        _val(
            "float_turnover", 68.2, "estimate", "medium",
            source_url="https://stockanalysis.com/stocks/fami/history/",
            notes="(Dec 8 vol 648,878,335 + Dec 9 vol 300,966,678) / float 13,929,341 ≈ 68.2×",
        ),
        _val("halt_count", None, "missing", notes="Needs exchange halt tape / Nasdaq LULD log"),
        _val(
            "time_to_peak_hours", 30.0, "estimate", "low",
            source_url="https://stockanalysis.com/stocks/fami/history/",
            notes="Approx calendar hours Dec 8 open → Dec 9 close (~1.5 sessions). Exact intraday peak time not sourced.",
        ),
        _val(
            "time_to_collapse_hours", 24.0, "estimate", "medium",
            source_url="https://stockanalysis.com/stocks/fami/history/",
            notes="Dec 9 close $2.25 → Dec 10 close $0.28 (~1 session / ~24h)",
        ),
        _val(
            "drawdown_from_peak_pct", -89.78, "confirmed", "high",
            source_url="https://stockanalysis.com/stocks/fami/history/",
            observed_at="2026-12-11",
            notes="(0.23 − 2.25) / 2.25 from Dec 9 close to Dec 11 close. Dec 11 low $0.19 ⇒ −91.6%.",
        ),
        _val(
            "return_1d_pct", -87.56, "confirmed", "high",
            source_url="https://stockanalysis.com/stocks/fami/history/",
            observed_at="2026-12-10",
            notes="Dec 10 close $0.28 vs Dec 9 close $2.25",
        ),
        _val(
            "return_3d_pct", None, "missing",
            notes="Needs third trading session after Dec 9 peak close; Dec 11 is only +2 sessions",
        ),
        _val("return_5d_pct", None, "missing", notes="Window still open as of Dec 11 2026"),
        _val("return_10d_pct", None, "missing"),
        _val("return_30d_pct", None, "missing"),
        _val(
            "announcement_datetime", "2026-12-09T09:00:00+00:00",
            "confirmed", "high",
            source_url="https://www.prnewswire.com/news-releases/farmmi-subsidiary-signs-construction-materials-delivery-cooperation-agreement-expanding-its-logistics-services-into-the-construction-materials-sector-302961690.html",
            observed_at="2026-12-09T09:00:00+00:00",
            available_at="2026-12-09T09:00:00+00:00",
            notes="PR Newswire Dec 9 2026, 04:00 ET. SuppChains × JWLONFLOOR construction-materials delivery agreement (effective Nov 25 2026).",
        ),
        _val(
            "catalyst_category", "contract", "confirmed", "high",
            source_url="https://www.prnewswire.com/news-releases/farmmi-subsidiary-signs-construction-materials-delivery-cooperation-agreement-expanding-its-logistics-services-into-the-construction-materials-sector-302961690.html",
        ),
        _val(
            "spike_preceded_announcement", True, "confirmed", "high",
            source_url="https://stockanalysis.com/stocks/fami/history/",
            notes="Dec 8 already +273% (close $0.38) before Dec 9 04:00 ET PR",
        ),
        _val(
            "announcement_financial_significance", "modest", "estimate", "medium",
            source_url="https://www.prnewswire.com/news-releases/farmmi-subsidiary-signs-construction-materials-delivery-cooperation-agreement-expanding-its-logistics-services-into-the-construction-materials-sector-302961690.html",
            notes="Logistics delivery cooperation; PR discloses no contract value / revenue guidance",
        ),
        _val(
            "social_media_attention", "moderate", "estimate", "low",
            source_url="https://www.tipranks.com/news/3-penny-stocks-to-watch-today-december-10",
            notes="Appeared on penny-stock watch lists / TipRanks Dec 10 wrap; not a quantified social-volume measure",
        ),
        _val(
            "manipulation_assessment", "no_evidence", "hypothesis", "medium",
            notes="Default: no confirmed manipulation. Suspected≠documented. No SEC/FINRA enforcement cited for this window.",
        ),
        _val(
            "alternative_explanations",
            "Pre-PR Dec 8 squeeze in thin float; news-driven speculative chase into Dec 9; "
            "post-PR liquidity vacuum into Dec 10–11; heavy prior dilution / nano-cap float dynamics; "
            "IEX vs consolidated tape discrepancies on free data feeds.",
            "hypothesis", "medium",
        ),
        _val(
            "paper_entry_price", 0.40, "confirmed", "high",
            observed_at="2026-12-09",
            notes="Paper short entry recorded in ShortLab research ($0.40)",
        ),
        _val(
            "paper_exit_price", 0.23, "estimate", "high",
            source_url="https://stockanalysis.com/stocks/fami/history/",
            observed_at="2026-12-11",
            notes="Mark to Dec 11 official close $0.23 (was ~$0.22 informal mark)",
        ),
        _val("paper_position_size", None, "missing"),
        _val("paper_realized_return_pct", None, "missing", notes="Position still research mark, not closed"),
        _val(
            "paper_unrealized_return_pct", 42.5, "estimate", "high",
            notes="Gross unrealized on short: (0.40 − 0.23) / 0.40 = 42.5%. Excludes borrow.",
        ),
        _val(
            "paper_mae_pct", -462.5, "estimate", "low",
            notes="If short from $0.40 through Dec 9 high $2.25: (0.40 − 2.25) / 0.40 = −462.5% (adverse). Entry timing vs peak unknown.",
        ),
        _val(
            "paper_mfe_pct", 42.5, "estimate", "medium",
            notes="Favorable mark at Dec 11 close $0.23 vs $0.40 entry",
        ),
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

    await db.execute(
        """
        CREATE TABLE IF NOT EXISTS catalog_seed_meta (
          key TEXT PRIMARY KEY,
          value TEXT NOT NULL,
          updated_at TEXT NOT NULL
        )
        """
    )
    cur = await db.execute(
        "SELECT value FROM catalog_seed_meta WHERE key = ?",
        ("fami_incident_revision",),
    )
    rev_row = await cur.fetchone()
    applied_revision = rev_row["value"] if rev_row else None
    refresh_seed = applied_revision != FAMI_SEED_REVISION

    cur = await db.execute("SELECT id, key FROM metric_definitions")
    key_to_id = {r["key"]: r["id"] for r in await cur.fetchall()}

    cur = await db.execute(
        "SELECT id FROM incidents WHERE ticker = ? AND title = ?",
        (FAMI_INCIDENT["ticker"], FAMI_INCIDENT["title"]),
    )
    existing = await cur.fetchone()
    if existing:
        incident_id = existing["id"]
        if refresh_seed:
            # One-time revision refresh of the canned case study only.
            await db.execute(
                """
                UPDATE incidents SET
                  company_name = ?, spike_start = ?, spike_end = ?, status = ?,
                  notes = ?, tags_json = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    FAMI_INCIDENT["company_name"],
                    FAMI_INCIDENT["spike_start"],
                    FAMI_INCIDENT["spike_end"],
                    FAMI_INCIDENT["status"],
                    FAMI_INCIDENT["notes"],
                    json.dumps(FAMI_INCIDENT["tags"]),
                    now,
                    incident_id,
                ),
            )
    else:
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
        refresh_seed = True

    for item in FAMI_INCIDENT["values"]:
        mid = key_to_id.get(item["key"])
        if not mid:
            continue
        val = item["value"]
        value_json = None if val is None else json.dumps(val)
        if refresh_seed:
            await db.execute(
                """
                INSERT INTO incident_metric_values (
                  incident_id, metric_id, value_json, verification_status, confidence,
                  source_url, observed_at, available_at, notes, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(incident_id, metric_id) DO UPDATE SET
                  value_json = excluded.value_json,
                  verification_status = excluded.verification_status,
                  confidence = excluded.confidence,
                  source_url = excluded.source_url,
                  observed_at = excluded.observed_at,
                  available_at = excluded.available_at,
                  notes = excluded.notes,
                  updated_at = excluded.updated_at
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
        else:
            # Subsequent startups: only fill gaps; never wipe user research.
            await db.execute(
                """
                INSERT INTO incident_metric_values (
                  incident_id, metric_id, value_json, verification_status, confidence,
                  source_url, observed_at, available_at, notes, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(incident_id, metric_id) DO UPDATE SET
                  value_json = excluded.value_json,
                  verification_status = excluded.verification_status,
                  confidence = excluded.confidence,
                  source_url = excluded.source_url,
                  observed_at = excluded.observed_at,
                  available_at = excluded.available_at,
                  notes = excluded.notes,
                  updated_at = excluded.updated_at
                WHERE incident_metric_values.value_json IS NULL
                   OR incident_metric_values.verification_status = 'missing'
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

    if refresh_seed:
        await db.execute(
            """
            INSERT INTO catalog_seed_meta (key, value, updated_at) VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
            """,
            ("fami_incident_revision", FAMI_SEED_REVISION, now),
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

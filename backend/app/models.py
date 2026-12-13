from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class WatchlistCreate(BaseModel):
    symbol: str = Field(min_length=1, max_length=12)
    name: str = ""
    notes: str = ""


class OrderCreate(BaseModel):
    symbol: str
    side: Literal["buy", "sell", "sell_short", "buy_to_cover"]
    order_type: Literal["market", "limit", "stop"] = "market"
    qty: float = Field(gt=0)
    limit_price: float | None = None
    stop_price: float | None = None
    notes: str = ""
    # Optional override for paper fill (research / replay)
    fill_price: float | None = None


class JournalCreate(BaseModel):
    title: str
    body: str
    symbol: str | None = None
    tags: list[str] = []


class JournalUpdate(BaseModel):
    title: str | None = None
    body: str | None = None
    symbol: str | None = None
    tags: list[str] | None = None


ValueType = Literal[
    "number", "percent", "currency", "date", "duration", "boolean",
    "text", "select", "multi_select", "calculated",
]


class MetricCreate(BaseModel):
    key: str = Field(min_length=1, max_length=64, pattern=r"^[a-z][a-z0-9_]*$")
    name: str
    description: str = ""
    value_type: ValueType
    unit: str = ""
    category: str = "general"
    formula: str = ""
    source: str = ""
    options: list[str] = []
    sort_order: int | None = None


class MetricUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    value_type: ValueType | None = None
    unit: str | None = None
    category: str | None = None
    formula: str | None = None
    source: str | None = None
    options: list[str] | None = None
    sort_order: int | None = None
    archived: bool | None = None


class MetricReorder(BaseModel):
    ordered_ids: list[int]


class IncidentCreate(BaseModel):
    ticker: str
    title: str
    company_name: str = ""
    spike_start: str | None = None
    spike_end: str | None = None
    status: Literal["draft", "research", "verified", "archived"] = "draft"
    notes: str = ""
    tags: list[str] = []


class IncidentUpdate(BaseModel):
    ticker: str | None = None
    title: str | None = None
    company_name: str | None = None
    spike_start: str | None = None
    spike_end: str | None = None
    status: Literal["draft", "research", "verified", "archived"] | None = None
    notes: str | None = None
    tags: list[str] | None = None


class MetricValueUpsert(BaseModel):
    value: Any = None
    verification_status: Literal["confirmed", "estimate", "hypothesis", "missing"] | None = None
    confidence: Literal["high", "medium", "low", "unknown"] | None = None
    source_url: str = ""
    observed_at: str | None = None
    available_at: str | None = None
    notes: str = ""


class ComparisonQuery(BaseModel):
    incident_ids: list[int] = []
    metric_keys: list[str] = []


class ComparisonViewSave(BaseModel):
    name: str
    metric_keys: list[str] = []
    incident_ids: list[int] = []
    sort: dict[str, Any] = {}
    filters: dict[str, Any] = {}
    group_by: str = ""


class HypothesisSave(BaseModel):
    title: str
    body: str = ""
    metric_keys: list[str] = []
    conditions: list[dict[str, Any]] = []
    analysis_mode: Literal["retrospective", "out_of_sample"] = "retrospective"

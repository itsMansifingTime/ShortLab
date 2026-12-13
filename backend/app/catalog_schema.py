"""Incident catalog DDL — EAV metrics so new research fields need no migrations."""

CATALOG_SCHEMA = """
CREATE TABLE IF NOT EXISTS metric_definitions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  key TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  description TEXT DEFAULT '',
  value_type TEXT NOT NULL
    CHECK (value_type IN (
      'number','percent','currency','date','duration','boolean',
      'text','select','multi_select','calculated'
    )),
  unit TEXT DEFAULT '',
  category TEXT NOT NULL DEFAULT 'general',
  formula TEXT DEFAULT '',
  source TEXT DEFAULT '',
  options_json TEXT DEFAULT '[]',
  sort_order INTEGER NOT NULL DEFAULT 0,
  archived INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS incidents (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ticker TEXT NOT NULL,
  company_name TEXT NOT NULL DEFAULT '',
  title TEXT NOT NULL,
  spike_start TEXT,
  spike_end TEXT,
  status TEXT NOT NULL DEFAULT 'draft'
    CHECK (status IN ('draft','research','verified','archived')),
  notes TEXT DEFAULT '',
  tags_json TEXT DEFAULT '[]',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS incident_metric_values (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  incident_id INTEGER NOT NULL REFERENCES incidents(id) ON DELETE CASCADE,
  metric_id INTEGER NOT NULL REFERENCES metric_definitions(id) ON DELETE CASCADE,
  value_json TEXT,
  verification_status TEXT NOT NULL DEFAULT 'missing'
    CHECK (verification_status IN ('confirmed','estimate','hypothesis','missing')),
  confidence TEXT NOT NULL DEFAULT 'unknown'
    CHECK (confidence IN ('high','medium','low','unknown')),
  source_url TEXT DEFAULT '',
  observed_at TEXT,
  available_at TEXT,
  notes TEXT DEFAULT '',
  updated_at TEXT NOT NULL,
  UNIQUE(incident_id, metric_id)
);

CREATE TABLE IF NOT EXISTS comparison_views (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  metric_keys_json TEXT NOT NULL DEFAULT '[]',
  incident_ids_json TEXT NOT NULL DEFAULT '[]',
  sort_json TEXT NOT NULL DEFAULT '{}',
  filters_json TEXT NOT NULL DEFAULT '{}',
  group_by TEXT DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS hypotheses (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  body TEXT NOT NULL DEFAULT '',
  metric_keys_json TEXT NOT NULL DEFAULT '[]',
  conditions_json TEXT NOT NULL DEFAULT '[]',
  analysis_mode TEXT NOT NULL DEFAULT 'retrospective'
    CHECK (analysis_mode IN ('retrospective','out_of_sample')),
  evaluation_json TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
"""

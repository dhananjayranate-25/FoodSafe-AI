import json
import sqlite3
from datetime import datetime
from pathlib import Path
from .config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS analysis_runs (
  run_id TEXT PRIMARY KEY,
  establishment_id TEXT NOT NULL,
  status TEXT NOT NULL,
  started_at TEXT NOT NULL,
  completed_at TEXT,
  risk_score REAL,
  probability REAL,
  priority_rank INTEGER,
  predicted_non_compliant INTEGER,
  model_version TEXT,
  result_json TEXT
);
CREATE TABLE IF NOT EXISTS analysis_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id TEXT NOT NULL,
  stage TEXT NOT NULL,
  status TEXT NOT NULL,
  message TEXT,
  duration_ms REAL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS inspector_feedback (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  establishment_id TEXT NOT NULL,
  run_id TEXT,
  predicted_non_compliant INTEGER,
  predicted_probability REAL,
  actual_outcome INTEGER NOT NULL,
  corrective_action_required INTEGER,
  notes TEXT,
  feature_json TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS model_versions (
  version TEXT PRIMARY KEY,
  status TEXT NOT NULL,
  created_at TEXT NOT NULL,
  metrics_json TEXT,
  artifact_path TEXT
);
CREATE TABLE IF NOT EXISTS audit_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  action TEXT NOT NULL,
  reference_id TEXT,
  detail_json TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS inspector_overrides (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  establishment_id TEXT NOT NULL,
  previous_priority INTEGER NOT NULL,
  new_priority INTEGER NOT NULL,
  override_reason TEXT NOT NULL,
  notes TEXT,
  user_id TEXT DEFAULT 'INSPECTOR_01',
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS inspection_records (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  establishment_id TEXT NOT NULL,
  inspection_date TEXT NOT NULL,
  outcome TEXT NOT NULL,
  findings TEXT,
  corrective_action TEXT,
  followup_required INTEGER DEFAULT 0,
  followup_date TEXT,
  inspector_id TEXT DEFAULT 'INSPECTOR_01',
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS route_plans (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  plan_id TEXT UNIQUE NOT NULL,
  plan_date TEXT NOT NULL,
  inspectors_count INTEGER NOT NULL,
  visits_per_day INTEGER NOT NULL,
  days INTEGER NOT NULL,
  total_visits INTEGER NOT NULL,
  route_json TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS evidence_attachments (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  attachment_id TEXT UNIQUE NOT NULL,
  establishment_id TEXT NOT NULL,
  inspection_id TEXT,
  filename TEXT NOT NULL,
  file_path TEXT NOT NULL,
  file_type TEXT NOT NULL,
  file_size INTEGER NOT NULL,
  uploaded_at TEXT NOT NULL
);
"""

def connect():
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    con = connect()
    con.executescript(SCHEMA)
    now = datetime.utcnow().isoformat()
    con.execute(
        "INSERT OR IGNORE INTO model_versions(version,status,created_at,metrics_json,artifact_path) VALUES(?,?,?,?,?)",
        ("RF-NC-v1.0", "ACTIVE", now, json.dumps({}), "backend/model/final_noncompliance_model_bundle.joblib")
    )
    con.commit(); con.close()

def execute(sql, params=(), fetch=False, many=False):
    con = connect(); cur = con.cursor()
    if many: cur.executemany(sql, params)
    else: cur.execute(sql, params)
    rows = cur.fetchall() if fetch else None
    con.commit(); con.close()
    return [dict(r) for r in rows] if rows is not None else None

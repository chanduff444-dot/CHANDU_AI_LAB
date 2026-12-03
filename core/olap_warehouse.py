"""
Chandu AI Lab — OLAP Data Warehouse & Multidimensional Cube Engine
==================================================================
Implements a complete OLAP pipeline for tracking and analyzing feature access
and memory/data usage across Chandu AI Lab:

    Data Sources (feature_access.jsonl, interactions.json, tool_log.json, ai_file_log.json)
        ↓
    ETL Pipeline (Extract → Transform → Load)
        ↓
    Star Schema Data Warehouse (SQLite: dim_time, dim_feature, dim_memory, dim_action, fact_feature_access)
        ↓
    OLAP Multidimensional Cube Engine (Roll-up, Drill-down, Slice, Dice, Pivot)
        ↓
    Interactive 3D Isometric Cube, Pivot Matrix, Charts & Dashboards
"""

from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
import os
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

try:
    import psutil
except ImportError:  # pragma: no cover
    psutil = None

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
DATA_DIR = "data"
LOGS_DIR = os.path.join(DATA_DIR, "logs")
WAREHOUSE_DIR = os.path.join(DATA_DIR, "warehouse")

FEATURE_ACCESS_LOG = os.path.join(LOGS_DIR, "feature_access.jsonl")
INTERACTIONS_LOG = os.path.join(LOGS_DIR, "interactions.json")
TOOL_LOG = os.path.join(DATA_DIR, "tool_log.json")
AI_FILE_LOG = os.path.join(DATA_DIR, "ai_file_log.json")
WAREHOUSE_DB = os.path.join(WAREHOUSE_DIR, "chandu_olap.db")

# ---------------------------------------------------------------------------
# Dimension Hierarchies, Feature Taxonomy & Memory Layers
# ---------------------------------------------------------------------------
FEATURE_CATEGORY_MAP: Dict[str, str] = {
    "Brain": "Core AI",
    "Builder": "Core AI",
    "Neocortex": "Core AI",
    "Floating Assistant": "Core AI",
    "Knowledge": "Knowledge & Files",
    "AI File Assistant": "Knowledge & Files",
    "Physics": "Simulations & Labs",
    "Game Lab": "Simulations & Labs",
    "Neural Network Visualiser": "Simulations & Labs",
    "Experiments": "Simulations & Labs",
    "Video Studio": "Simulations & Labs",
    "Turing Machine Lab": "Simulations & Labs",
    "Automata Workbench": "Simulations & Labs",
    "Tool System": "DevOps & Tools",
    "GitHub": "DevOps & Tools",
    "Dashboard": "Analytics & System",
    "System Dashboard": "Analytics & System",
    "OLAP Warehouse": "Analytics & System",
    "AI Operations Hub": "Analytics & System",
    "System Setup": "Analytics & System",
}

FEATURE_DEFAULT_MEMORY_LAYER: Dict[str, str] = {
    "Brain": "Chroma Memory",
    "Builder": "Project Store",
    "Neocortex": "Model Cache",
    "Floating Assistant": "Chroma Memory",
    "Knowledge": "Vector Store (RAG)",
    "AI File Assistant": "File & Tool Data",
    "Physics": "Simulation State",
    "Game Lab": "RL Model Store",
    "Neural Network Visualiser": "Model Cache",
    "Experiments": "Simulation State",
    "Video Studio": "Media & Video Store",
    "Turing Machine Lab": "Simulation State",
    "Automata Workbench": "Simulation State",
    "Tool System": "File & Tool Data",
    "GitHub": "File & Tool Data",
    "Dashboard": "Analytics Logs",
    "System Dashboard": "Analytics Logs",
    "OLAP Warehouse": "OLAP Warehouse",
    "AI Operations Hub": "Analytics Logs",
    "System Setup": "Analytics Logs",
}

MEMORY_TIER_MAP: Dict[str, str] = {
    "Vector Store (RAG)": "Long-Term Semantic",
    "Chroma Memory": "Long-Term Semantic",
    "Project Store": "Structured State",
    "RL Model Store": "Model Weights",
    "Model Cache": "Model Weights",
    "File & Tool Data": "Workspace Storage",
    "Simulation State": "Working Memory",
    "Analytics Logs": "Operational Logs",
    "OLAP Warehouse": "Analytical Warehouse",
    "Media & Video Store": "Workspace Storage",
}

TIME_HIERARCHY: List[str] = ["year", "quarter", "month_label", "date", "hour_label"]
FEATURE_HIERARCHY: List[str] = ["feature_category", "feature_name", "action_type"]
MEMORY_HIERARCHY: List[str] = ["memory_tier", "memory_layer"]
ENGINE_HIERARCHY: List[str] = ["access_source", "model_or_engine", "status"]

DIMENSION_LABELS: Dict[str, str] = {
    "year": "Year",
    "quarter": "Quarter",
    "month_label": "Month",
    "date": "Day (Date)",
    "hour_label": "Hour",
    "day_of_week": "Day of Week",
    "feature_category": "Feature Category",
    "feature_name": "Feature",
    "memory_tier": "Memory Tier",
    "memory_layer": "Memory / Data Layer",
    "access_source": "Data Source",
    "action_type": "Action Type",
    "model_or_engine": "Model / Engine",
    "status": "Status",
    "session_id": "Session",
}

MEASURE_CONFIG: Dict[str, Tuple[str, str]] = {
    "Access Count": ("access_count", "sum"),
    "Memory / Data (KB)": ("memory_kb", "sum"),
    "Total Duration (s)": ("duration_sec", "sum"),
    "Avg Duration (s)": ("duration_sec", "mean"),
    "Total Payload (bytes)": ("payload_size", "sum"),
    "Success Rate (%)": ("success_pct", "mean"),
}


def get_feature_category(feature_name: str) -> str:
    return FEATURE_CATEGORY_MAP.get(feature_name, "Other")


def get_memory_layer(feature_name: str, explicit_layer: Optional[str] = None) -> str:
    if explicit_layer:
        return explicit_layer
    return FEATURE_DEFAULT_MEMORY_LAYER.get(feature_name, "Working Memory")


def get_memory_tier(memory_layer: str) -> str:
    return MEMORY_TIER_MAP.get(memory_layer, "Working Memory")


# ---------------------------------------------------------------------------
# Operational Access Logger (Data Source)
# ---------------------------------------------------------------------------
def ensure_directories() -> None:
    os.makedirs(LOGS_DIR, exist_ok=True)
    os.makedirs(WAREHOUSE_DIR, exist_ok=True)


def get_live_process_metrics() -> Dict[str, Any]:
    """Read real-time OS process telemetry for the running Chandu AI Lab process."""
    pid = os.getpid()
    if psutil is None:
        return {
            "pid": pid,
            "rss_mb": 0.0,
            "rss_kb": 0.0,
            "cpu_pct": 0.0,
            "threads": 0,
            "timestamp": datetime.now().strftime("%H:%M:%S"),
        }
    try:
        proc = psutil.Process(pid)
        mem = proc.memory_info()
        rss_kb = round(mem.rss / 1024.0, 2)
        rss_mb = round(mem.rss / (1024.0 * 1024.0), 2)
        cpu_pct = round(proc.cpu_percent(interval=0.05), 1)
        threads = proc.num_threads()
    except Exception:
        rss_kb, rss_mb, cpu_pct, threads = 0.0, 0.0, 0.0, 0
    return {
        "pid": pid,
        "rss_mb": rss_mb,
        "rss_kb": rss_kb,
        "cpu_pct": cpu_pct,
        "threads": threads,
        "timestamp": datetime.now().strftime("%H:%M:%S"),
    }


def log_feature_access(
    feature_name: str,
    action_type: str = "page_visit",
    session_id: str = "default",
    duration_sec: float = 0.0,
    model_or_engine: str = "ui",
    payload_size: int = 0,
    memory_layer: Optional[str] = None,
    memory_kb: Optional[float] = None,
    status: str = "success",
    details: str = "",
    timestamp: Optional[str] = None,
) -> Dict[str, Any]:
    """Append a real-time feature-access event (with live process memory) to JSONL."""
    ensure_directories()
    ts = timestamp or datetime.now().isoformat(timespec="seconds")
    resolved_layer = get_memory_layer(feature_name, memory_layer)
    if memory_kb is not None:
        resolved_kb = round(float(memory_kb), 2)
    else:
        proc_stats = get_live_process_metrics()
        # Record real process RSS (KB) if available, otherwise payload KB
        resolved_kb = proc_stats["rss_kb"] if proc_stats["rss_kb"] > 0 else round(max(1.0, payload_size / 1024.0), 2)
    event = {
        "timestamp": ts,
        "session_id": session_id,
        "feature_name": feature_name,
        "feature_category": get_feature_category(feature_name),
        "memory_layer": resolved_layer,
        "memory_tier": get_memory_tier(resolved_layer),
        "access_source": "feature_access",
        "action_type": action_type,
        "model_or_engine": model_or_engine,
        "duration_sec": round(float(duration_sec), 2),
        "payload_size": int(payload_size),
        "memory_kb": resolved_kb,
        "status": status,
        "details": str(details)[:240],
    }
    with open(FEATURE_ACCESS_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(event) + "\n")
    return event


# ---------------------------------------------------------------------------
# Star Schema Data Warehouse Initialization
# ---------------------------------------------------------------------------
@contextmanager
def _connect(db_path: str = WAREHOUSE_DB):
    ensure_directories()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_warehouse(db_path: str = WAREHOUSE_DB) -> None:
    """Create Star Schema tables (dim_time, dim_feature, dim_memory, dim_action, fact_feature_access)."""
    with _connect(db_path) as conn:
        # Migrate gracefully if an older schema without dim_memory exists
        cols = [
            row["name"]
            for row in conn.execute("PRAGMA table_info(fact_feature_access)").fetchall()
        ]
        if cols and "memory_key" not in cols:
            conn.executescript(
                """
                DROP TABLE IF EXISTS fact_feature_access;
                DROP TABLE IF EXISTS dim_time;
                DROP TABLE IF EXISTS dim_feature;
                DROP TABLE IF EXISTS dim_memory;
                DROP TABLE IF EXISTS dim_action;
                """
            )

        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS dim_time (
                time_key     TEXT PRIMARY KEY,
                date         TEXT NOT NULL,
                year         INTEGER NOT NULL,
                quarter      TEXT NOT NULL,
                month        INTEGER NOT NULL,
                month_name   TEXT NOT NULL,
                month_label  TEXT NOT NULL,
                day          INTEGER NOT NULL,
                hour         INTEGER NOT NULL,
                hour_label   TEXT NOT NULL,
                day_of_week  TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS dim_feature (
                feature_key      INTEGER PRIMARY KEY AUTOINCREMENT,
                feature_name     TEXT NOT NULL,
                feature_category TEXT NOT NULL,
                access_source    TEXT NOT NULL,
                UNIQUE(feature_name, feature_category, access_source)
            );

            CREATE TABLE IF NOT EXISTS dim_memory (
                memory_key   INTEGER PRIMARY KEY AUTOINCREMENT,
                memory_layer TEXT NOT NULL,
                memory_tier  TEXT NOT NULL,
                UNIQUE(memory_layer, memory_tier)
            );

            CREATE TABLE IF NOT EXISTS dim_action (
                action_key      INTEGER PRIMARY KEY AUTOINCREMENT,
                action_type     TEXT NOT NULL,
                model_or_engine TEXT NOT NULL,
                status          TEXT NOT NULL,
                UNIQUE(action_type, model_or_engine, status)
            );

            CREATE TABLE IF NOT EXISTS fact_feature_access (
                event_id      TEXT PRIMARY KEY,
                time_key      TEXT NOT NULL,
                feature_key   INTEGER NOT NULL,
                memory_key    INTEGER NOT NULL,
                action_key    INTEGER NOT NULL,
                session_id    TEXT NOT NULL,
                access_count  INTEGER NOT NULL DEFAULT 1,
                duration_sec  REAL NOT NULL DEFAULT 0.0,
                payload_size  INTEGER NOT NULL DEFAULT 0,
                memory_kb     REAL NOT NULL DEFAULT 0.0,
                success_flag  INTEGER NOT NULL DEFAULT 1,
                details       TEXT DEFAULT '',
                raw_timestamp TEXT NOT NULL,
                FOREIGN KEY (time_key) REFERENCES dim_time(time_key),
                FOREIGN KEY (feature_key) REFERENCES dim_feature(feature_key),
                FOREIGN KEY (memory_key) REFERENCES dim_memory(memory_key),
                FOREIGN KEY (action_key) REFERENCES dim_action(action_key)
            );

            CREATE INDEX IF NOT EXISTS idx_fact_time ON fact_feature_access(time_key);
            CREATE INDEX IF NOT EXISTS idx_fact_feature ON fact_feature_access(feature_key);
            CREATE INDEX IF NOT EXISTS idx_fact_memory ON fact_feature_access(memory_key);
            CREATE INDEX IF NOT EXISTS idx_fact_action ON fact_feature_access(action_key);
            """
        )


# ---------------------------------------------------------------------------
# ETL Pipeline: Extract → Transform → Load
# ---------------------------------------------------------------------------
def _parse_timestamp(raw: Any) -> Optional[datetime]:
    if not raw:
        return None
    text = str(raw).strip()
    for fmt in (
        None,
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
    ):
        try:
            if fmt is None:
                return datetime.fromisoformat(text.replace("Z", "+00:00")).replace(tzinfo=None)
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def _make_event_id(source: str, raw_ts: str, feature: str, action: str, details: str, idx: int) -> str:
    payload = f"{source}|{raw_ts}|{feature}|{action}|{details}|{idx}"
    return hashlib.sha1(payload.encode("utf-8")).hexdigest()[:20]


def _classify_interaction_action(query: str, retrieval_used: bool) -> str:
    lower = (query or "").lower()
    if retrieval_used:
        return "rag_query"
    if any(k in lower for k in ("code", "python", "function", "class", "error", "bug", "debug", "script", "algorithm")):
        return "code_query"
    if any(k in lower for k in ("explain", "define", "theory", "concept", "why", "derive", "proof")):
        return "theory_query"
    return "general_query"


def extract_all_sources() -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    """
    EXTRACT stage: Read raw records from all Chandu AI Lab operational log sources.
    """
    events: List[Dict[str, Any]] = []
    source_counts: Dict[str, int] = {
        "feature_access": 0,
        "interactions": 0,
        "tool_log": 0,
        "ai_file_log": 0,
    }

    # 1. Live feature access log (JSONL)
    if os.path.exists(FEATURE_ACCESS_LOG):
        with open(FEATURE_ACCESS_LOG, "r", encoding="utf-8") as f:
            for idx, line in enumerate(f):
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                feature = rec.get("feature_name", "Unknown")
                action = rec.get("action_type", "page_visit")
                raw_ts = str(rec.get("timestamp", ""))
                details = str(rec.get("details", ""))
                mem_layer = get_memory_layer(feature, rec.get("memory_layer"))
                payload_size = int(rec.get("payload_size", 0) or 0)
                mem_kb = float(rec.get("memory_kb", 0.0) or max(1.0, payload_size / 1024.0))
                events.append(
                    {
                        "event_id": _make_event_id("feature_access", raw_ts, feature, action, details, idx),
                        "raw_timestamp": raw_ts,
                        "feature_name": feature,
                        "feature_category": rec.get("feature_category") or get_feature_category(feature),
                        "memory_layer": mem_layer,
                        "memory_tier": rec.get("memory_tier") or get_memory_tier(mem_layer),
                        "access_source": "feature_access",
                        "action_type": action,
                        "model_or_engine": rec.get("model_or_engine", "ui") or "ui",
                        "status": rec.get("status", "success") or "success",
                        "session_id": rec.get("session_id", "default") or "default",
                        "duration_sec": float(rec.get("duration_sec", 0.0) or 0.0),
                        "payload_size": payload_size,
                        "memory_kb": round(mem_kb, 2),
                        "details": details,
                    }
                )
                source_counts["feature_access"] += 1

    # 2. Brain / LLM interactions log (JSON)
    if os.path.exists(INTERACTIONS_LOG):
        try:
            with open(INTERACTIONS_LOG, "r", encoding="utf-8") as f:
                records = json.load(f)
            if isinstance(records, list):
                for idx, rec in enumerate(records):
                    raw_ts = str(rec.get("timestamp", ""))
                    query = str(rec.get("query", ""))
                    retrieval_used = bool(rec.get("retrieval_used", False))
                    feature = "Knowledge" if retrieval_used else "Brain"
                    mem_layer = "Vector Store (RAG)" if retrieval_used else "Chroma Memory"
                    action = _classify_interaction_action(query, retrieval_used)
                    model = str(rec.get("model_used", "unknown") or "unknown")
                    resp_len = int(rec.get("response_length", 0) or 0)
                    total_bytes = resp_len + len(query)
                    events.append(
                        {
                            "event_id": _make_event_id("interactions", raw_ts, feature, action, query[:80], idx),
                            "raw_timestamp": raw_ts,
                            "feature_name": feature,
                            "feature_category": get_feature_category(feature),
                            "memory_layer": mem_layer,
                            "memory_tier": get_memory_tier(mem_layer),
                            "access_source": "interactions",
                            "action_type": action,
                            "model_or_engine": model,
                            "status": "success" if resp_len > 0 else "empty",
                            "session_id": f"day-{raw_ts[:10]}" if len(raw_ts) >= 10 else "historical",
                            "duration_sec": round(max(0.5, resp_len / 180.0), 2),
                            "payload_size": total_bytes,
                            "memory_kb": round(max(0.5, (total_bytes * 2.5) / 1024.0), 2),
                            "details": query[:200],
                        }
                    )
                    source_counts["interactions"] += 1
        except (OSError, json.JSONDecodeError):
            pass

    # 3. Tool System log (JSON)
    if os.path.exists(TOOL_LOG):
        try:
            with open(TOOL_LOG, "r", encoding="utf-8") as f:
                records = json.load(f)
            if isinstance(records, list):
                for idx, rec in enumerate(records):
                    raw_ts = str(rec.get("timestamp", ""))
                    tool_name = str(rec.get("tool", "tool_exec") or "tool_exec")
                    mode = str(rec.get("mode", "Tool System") or "Tool System")
                    result = rec.get("result") if isinstance(rec.get("result"), dict) else {}
                    ok = bool(result.get("success", True))
                    size = int(result.get("size", 0) or 0)
                    req_text = str(rec.get("request", ""))[:200]
                    mem_layer = "File & Tool Data"
                    events.append(
                        {
                            "event_id": _make_event_id("tool_log", raw_ts, "Tool System", tool_name, req_text[:80], idx),
                            "raw_timestamp": raw_ts,
                            "feature_name": "Tool System",
                            "feature_category": get_feature_category("Tool System"),
                            "memory_layer": mem_layer,
                            "memory_tier": get_memory_tier(mem_layer),
                            "access_source": "tool_log",
                            "action_type": tool_name,
                            "model_or_engine": mode,
                            "status": "success" if ok else "error",
                            "session_id": f"day-{raw_ts[:10]}" if len(raw_ts) >= 10 else "historical",
                            "duration_sec": 1.0,
                            "payload_size": size + len(req_text),
                            "memory_kb": round(max(0.5, (size + len(req_text)) / 1024.0), 2),
                            "details": req_text,
                        }
                    )
                    source_counts["tool_log"] += 1
        except (OSError, json.JSONDecodeError):
            pass

    # 4. AI File Assistant log (JSON)
    if os.path.exists(AI_FILE_LOG):
        try:
            with open(AI_FILE_LOG, "r", encoding="utf-8") as f:
                records = json.load(f)
            if isinstance(records, list):
                for idx, rec in enumerate(records):
                    raw_ts = str(rec.get("time") or rec.get("timestamp") or "")
                    action = str(rec.get("action", "file_action") or "file_action")
                    filename = str(rec.get("file", ""))
                    mem_layer = "File & Tool Data"
                    events.append(
                        {
                            "event_id": _make_event_id("ai_file_log", raw_ts, "AI File Assistant", action, filename, idx),
                            "raw_timestamp": raw_ts,
                            "feature_name": "AI File Assistant",
                            "feature_category": get_feature_category("AI File Assistant"),
                            "memory_layer": mem_layer,
                            "memory_tier": get_memory_tier(mem_layer),
                            "access_source": "ai_file_log",
                            "action_type": action,
                            "model_or_engine": "file_ai",
                            "status": "success",
                            "session_id": f"day-{raw_ts[:10]}" if len(raw_ts) >= 10 else "historical",
                            "duration_sec": 2.0,
                            "payload_size": max(128, len(filename) * 16),
                            "memory_kb": 1.5,
                            "details": filename,
                        }
                    )
                    source_counts["ai_file_log"] += 1
        except (OSError, json.JSONDecodeError):
            pass

    return events, source_counts


def run_etl(db_path: str = WAREHOUSE_DB) -> Dict[str, Any]:
    """
    Full ETL Pipeline:
      1. Extract from all operational JSON / JSONL logs.
      2. Transform timestamps into time hierarchy & clean dimension keys.
      3. Load idempotently into SQLite Star Schema Data Warehouse.
    """
    init_warehouse(db_path)
    raw_events, source_counts = extract_all_sources()

    inserted_facts = 0
    skipped_invalid = 0

    with _connect(db_path) as conn:
        cur = conn.cursor()

        for ev in raw_events:
            dt = _parse_timestamp(ev["raw_timestamp"])
            if dt is None:
                skipped_invalid += 1
                continue

            # --- Transform Time Dimension ---
            quarter_num = (dt.month - 1) // 3 + 1
            time_key = dt.strftime("%Y-%m-%dT%H")
            date_str = dt.strftime("%Y-%m-%d")
            month_name = dt.strftime("%b")
            month_label = dt.strftime("%Y-%m")
            hour_label = f"{dt.hour:02d}:00"
            day_of_week = dt.strftime("%a")
            quarter_str = f"{dt.year}-Q{quarter_num}"

            cur.execute(
                """
                INSERT OR IGNORE INTO dim_time (
                    time_key, date, year, quarter, month, month_name,
                    month_label, day, hour, hour_label, day_of_week
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    time_key,
                    date_str,
                    dt.year,
                    quarter_str,
                    dt.month,
                    month_name,
                    month_label,
                    dt.day,
                    dt.hour,
                    hour_label,
                    day_of_week,
                ),
            )

            # --- Transform Feature Dimension ---
            cur.execute(
                """
                INSERT OR IGNORE INTO dim_feature (feature_name, feature_category, access_source)
                VALUES (?, ?, ?)
                """,
                (ev["feature_name"], ev["feature_category"], ev["access_source"]),
            )
            cur.execute(
                """
                SELECT feature_key FROM dim_feature
                WHERE feature_name = ? AND feature_category = ? AND access_source = ?
                """,
                (ev["feature_name"], ev["feature_category"], ev["access_source"]),
            )
            feature_key = cur.fetchone()["feature_key"]

            # --- Transform Memory / Data Layer Dimension ---
            cur.execute(
                """
                INSERT OR IGNORE INTO dim_memory (memory_layer, memory_tier)
                VALUES (?, ?)
                """,
                (ev["memory_layer"], ev["memory_tier"]),
            )
            cur.execute(
                """
                SELECT memory_key FROM dim_memory
                WHERE memory_layer = ? AND memory_tier = ?
                """,
                (ev["memory_layer"], ev["memory_tier"]),
            )
            memory_key = cur.fetchone()["memory_key"]

            # --- Transform Action Dimension ---
            cur.execute(
                """
                INSERT OR IGNORE INTO dim_action (action_type, model_or_engine, status)
                VALUES (?, ?, ?)
                """,
                (ev["action_type"], ev["model_or_engine"], ev["status"]),
            )
            cur.execute(
                """
                SELECT action_key FROM dim_action
                WHERE action_type = ? AND model_or_engine = ? AND status = ?
                """,
                (ev["action_type"], ev["model_or_engine"], ev["status"]),
            )
            action_key = cur.fetchone()["action_key"]

            # --- Load Fact Table (idempotent via event_id PRIMARY KEY) ---
            success_flag = 1 if str(ev["status"]).lower() == "success" else 0
            cur.execute(
                """
                INSERT OR IGNORE INTO fact_feature_access (
                    event_id, time_key, feature_key, memory_key, action_key, session_id,
                    access_count, duration_sec, payload_size, memory_kb, success_flag,
                    details, raw_timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ev["event_id"],
                    time_key,
                    feature_key,
                    memory_key,
                    action_key,
                    ev["session_id"],
                    ev["duration_sec"],
                    ev["payload_size"],
                    ev["memory_kb"],
                    success_flag,
                    ev["details"],
                    ev["raw_timestamp"],
                ),
            )
            if cur.rowcount > 0:
                inserted_facts += 1

        conn.commit()

    summary = get_warehouse_summary(db_path)
    return {
        "source_counts": source_counts,
        "extracted_total": len(raw_events),
        "newly_loaded": inserted_facts,
        "skipped_invalid": skipped_invalid,
        "warehouse": summary,
    }


def get_warehouse_summary(db_path: str = WAREHOUSE_DB) -> Dict[str, int]:
    init_warehouse(db_path)
    with _connect(db_path) as conn:
        return {
            "fact_feature_access": conn.execute("SELECT COUNT(*) FROM fact_feature_access").fetchone()[0],
            "dim_time": conn.execute("SELECT COUNT(*) FROM dim_time").fetchone()[0],
            "dim_feature": conn.execute("SELECT COUNT(*) FROM dim_feature").fetchone()[0],
            "dim_memory": conn.execute("SELECT COUNT(*) FROM dim_memory").fetchone()[0],
            "dim_action": conn.execute("SELECT COUNT(*) FROM dim_action").fetchone()[0],
        }


def get_disk_memory_footprint() -> List[Dict[str, Any]]:
    """Measure live disk footprint (KB) of Chandu AI Lab's actual data & memory stores."""
    targets = [
        ("Vector Store (RAG)", os.path.join(DATA_DIR, "vector_store")),
        ("Chroma Memory", os.path.join(DATA_DIR, "memory_store")),
        ("RL Model Store", os.path.join(DATA_DIR, "models")),
        ("Project Store", os.path.join(DATA_DIR, "projects")),
        ("Analytics Logs", os.path.join(DATA_DIR, "logs")),
        ("OLAP Warehouse", WAREHOUSE_DIR),
    ]
    rows = []
    for label, path in targets:
        total_bytes = 0
        file_count = 0
        if os.path.exists(path):
            for root, _, files in os.walk(path):
                for fname in files:
                    fpath = os.path.join(root, fname)
                    try:
                        total_bytes += os.path.getsize(fpath)
                        file_count += 1
                    except OSError:
                        pass
        rows.append(
            {
                "Memory Layer": label,
                "Memory Tier": get_memory_tier(label),
                "Files": file_count,
                "Disk Size (KB)": round(total_bytes / 1024.0, 2),
            }
        )
    return rows


def query_warehouse_table(table_name: str, limit: int = 200, db_path: str = WAREHOUSE_DB) -> pd.DataFrame:
    allowed = {"fact_feature_access", "dim_time", "dim_feature", "dim_memory", "dim_action"}
    if table_name not in allowed:
        raise ValueError(f"Unsupported table: {table_name}")
    init_warehouse(db_path)
    with _connect(db_path) as conn:
        order_col = "raw_timestamp DESC" if table_name == "fact_feature_access" else "1 DESC"
        return pd.read_sql_query(f"SELECT * FROM {table_name} ORDER BY {order_col} LIMIT ?", conn, params=(limit,))


def run_analytical_sql(sql: str, db_path: str = WAREHOUSE_DB) -> pd.DataFrame:
    """Execute a read-only SELECT query against the Star Schema Data Warehouse."""
    cleaned = sql.strip().lower()
    if not cleaned.startswith("select"):
        raise ValueError("Only read-only SELECT queries are permitted in the OLAP Explorer.")
    init_warehouse(db_path)
    with _connect(db_path) as conn:
        return pd.read_sql_query(sql, conn)


# ---------------------------------------------------------------------------
# OLAP Multidimensional Cube Engine
# ---------------------------------------------------------------------------
class OLAPCube:
    """
    Multidimensional OLAP Cube backed by the Chandu AI Lab Star Schema Data Warehouse.

    Core 3D Axes (matching the classic OLAP Cube model):
      - Y Axis (Features):   feature_category -> feature_name -> action_type
      - X Axis (Memory):     memory_tier -> memory_layer (or model_or_engine)
      - Z Axis (Time):       year -> quarter -> month_label -> date -> hour_label

    Measures:
      - access_count, memory_kb, duration_sec, payload_size, success_pct

    5 OLAP Operations:
      - rollup()     : Summarize / zoom out along a dimension hierarchy
      - drilldown()  : Zoom in from a parent dimension value to a finer child level
      - slice()      : Lock a single value on one dimension
      - dice()       : Apply multiple filters across multiple dimensions (sub-cube)
      - pivot()      : Rotate cube orientation into a 2D cross-tab matrix
    """

    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        if not self.df.empty and "success_pct" not in self.df.columns:
            self.df["success_pct"] = self.df["success_flag"] * 100.0

    @classmethod
    def from_warehouse(cls, db_path: str = WAREHOUSE_DB, auto_etl: bool = True) -> "OLAPCube":
        if auto_etl:
            run_etl(db_path)
        else:
            init_warehouse(db_path)

        sql = """
            SELECT
                f.event_id,
                f.session_id,
                f.access_count,
                f.duration_sec,
                f.payload_size,
                f.memory_kb,
                f.success_flag,
                f.details,
                f.raw_timestamp,
                t.time_key,
                t.date,
                t.year,
                t.quarter,
                t.month,
                t.month_name,
                t.month_label,
                t.day,
                t.hour,
                t.hour_label,
                t.day_of_week,
                feat.feature_name,
                feat.feature_category,
                feat.access_source,
                mem.memory_layer,
                mem.memory_tier,
                act.action_type,
                act.model_or_engine,
                act.status
            FROM fact_feature_access f
            JOIN dim_time t       ON f.time_key = t.time_key
            JOIN dim_feature feat ON f.feature_key = feat.feature_key
            JOIN dim_memory mem   ON f.memory_key = mem.memory_key
            JOIN dim_action act   ON f.action_key = act.action_key
            ORDER BY f.raw_timestamp DESC
        """
        with _connect(db_path) as conn:
            df = pd.read_sql_query(sql, conn)
        return cls(df)

    @property
    def is_empty(self) -> bool:
        return self.df.empty

    def distinct_values(self, dimension: str) -> List[Any]:
        if self.df.empty or dimension not in self.df.columns:
            return []
        return sorted(self.df[dimension].dropna().unique().tolist())

    # 1. ROLL-UP (Zoom out / Summarize)
    def rollup(
        self,
        group_dims: List[str],
        measure_label: str = "Access Count",
    ) -> pd.DataFrame:
        if self.df.empty:
            return pd.DataFrame()
        col, agg = MEASURE_CONFIG[measure_label]
        grouped = (
            self.df.groupby(group_dims, as_index=False)
            .agg(
                Value=(col, agg),
                Accesses=("access_count", "sum"),
                Memory_KB=("memory_kb", "sum"),
                Avg_Duration_Sec=("duration_sec", "mean"),
            )
            .sort_values("Value", ascending=False)
        )
        grouped["Value"] = grouped["Value"].round(2)
        grouped["Memory_KB"] = grouped["Memory_KB"].round(2)
        grouped["Avg_Duration_Sec"] = grouped["Avg_Duration_Sec"].round(2)
        grouped.rename(columns={"Value": measure_label}, inplace=True)
        return grouped

    # 2. DRILL-DOWN (Zoom in / More details)
    def drilldown(
        self,
        parent_dim: str,
        parent_value: Any,
        child_dim: str,
        measure_label: str = "Access Count",
    ) -> pd.DataFrame:
        if self.df.empty:
            return pd.DataFrame()
        sub = self.slice(parent_dim, parent_value)
        if sub.is_empty:
            return pd.DataFrame()
        return sub.rollup([child_dim], measure_label=measure_label)

    # 3. SLICE (Select one value of one dimension)
    def slice(self, dimension: str, value: Any) -> "OLAPCube":
        if self.df.empty or dimension not in self.df.columns:
            return OLAPCube(self.df.iloc[0:0])
        mask = self.df[dimension].astype(str) == str(value)
        return OLAPCube(self.df[mask])

    # 4. DICE (Select multiple values / conditions across multiple dimensions)
    def dice(self, filters: Dict[str, List[Any]]) -> "OLAPCube":
        if self.df.empty:
            return OLAPCube(self.df.iloc[0:0])
        sub = self.df
        for dim, allowed_vals in filters.items():
            if not allowed_vals or dim not in sub.columns:
                continue
            allowed_str = {str(v) for v in allowed_vals}
            sub = sub[sub[dim].astype(str).isin(allowed_str)]
        return OLAPCube(sub)

    # 5. PIVOT / ROTATE (Change orientation of rows vs columns)
    def pivot(
        self,
        row_dim: str,
        col_dim: str,
        measure_label: str = "Access Count",
        include_totals: bool = True,
    ) -> pd.DataFrame:
        if self.df.empty or row_dim == col_dim:
            return pd.DataFrame()
        col, agg = MEASURE_CONFIG[measure_label]
        table = pd.pivot_table(
            self.df,
            values=col,
            index=row_dim,
            columns=col_dim,
            aggfunc=agg,
            fill_value=0,
            margins=include_totals,
            margins_name="Total",
        )
        return table.round(2)

    def build_3d_cube_grid(
        self,
        y_dim: str,
        x_dim: str,
        z_dim: str,
        measure_label: str = "Access Count",
        max_per_axis: int = 4,
    ) -> Dict[str, Any]:
        """
        Build a structured 3D voxel tensor (Y x X x Z) for the isometric OLAP cube visualizer.
        Automatically picks up to `max_per_axis` top/ordered labels on each axis so the 3D
        cube stays crisp and readable like the classic 4x4x4 OLAP cube diagram.
        """
        col, agg = MEASURE_CONFIG[measure_label]
        if self.df.empty:
            return {
                "y_dim": y_dim,
                "x_dim": x_dim,
                "z_dim": z_dim,
                "y_labels": [],
                "x_labels": [],
                "z_labels": [],
                "cells": {},
                "max_val": 0.0,
            }

        def _pick_labels(dim: str) -> List[str]:
            if dim in ("year", "quarter", "month_label", "date", "hour_label"):
                vals = sorted(self.df[dim].dropna().astype(str).unique().tolist())
                return vals[-max_per_axis:]
            ranked = (
                self.df.groupby(dim)["access_count"]
                .sum()
                .sort_values(ascending=False)
                .index.astype(str)
                .tolist()
            )
            return ranked[:max_per_axis]

        y_labels = _pick_labels(y_dim)
        x_labels = _pick_labels(x_dim)
        z_labels = _pick_labels(z_dim)

        sub = self.df[
            self.df[y_dim].astype(str).isin(y_labels)
            & self.df[x_dim].astype(str).isin(x_labels)
            & self.df[z_dim].astype(str).isin(z_labels)
        ]

        cells: Dict[str, Dict[str, float]] = {}
        max_val = 0.0
        if not sub.empty:
            sub = sub.copy()
            sub["_y"] = sub[y_dim].astype(str)
            sub["_x"] = sub[x_dim].astype(str)
            sub["_z"] = sub[z_dim].astype(str)
            grouped = sub.groupby(
                ["_y", "_x", "_z"],
                as_index=False,
            ).agg(
                metric=(col, agg),
                accesses=("access_count", "sum"),
                memory_kb=("memory_kb", "sum"),
                duration_sec=("duration_sec", "sum"),
                success_pct=("success_pct", "mean"),
            )
            for _, row in grouped.iterrows():
                key = f"{row['_y']}|{row['_x']}|{row['_z']}"
                val = round(float(row["metric"]), 2)
                max_val = max(max_val, val)
                cells[key] = {
                    "value": val,
                    "accesses": int(row["accesses"]),
                    "memory_kb": round(float(row["memory_kb"]), 2),
                    "duration_sec": round(float(row["duration_sec"]), 2),
                    "success_pct": round(float(row["success_pct"]), 1),
                }

        return {
            "y_dim": y_dim,
            "x_dim": x_dim,
            "z_dim": z_dim,
            "y_labels": y_labels,
            "x_labels": x_labels,
            "z_labels": z_labels,
            "cells": cells,
            "max_val": max_val,
        }


# ---------------------------------------------------------------------------
# Predefined Analytical SQL Queries for Star Schema Explorer
# ---------------------------------------------------------------------------
PRESET_WAREHOUSE_QUERIES: Dict[str, str] = {
    "Feature × Memory Layer Matrix": """
SELECT
    feat.feature_category,
    feat.feature_name,
    mem.memory_layer,
    SUM(f.access_count) AS total_accesses,
    ROUND(SUM(f.memory_kb), 2) AS total_memory_kb,
    ROUND(AVG(f.success_flag) * 100, 1) AS success_rate_pct
FROM fact_feature_access f
JOIN dim_feature feat ON f.feature_key = feat.feature_key
JOIN dim_memory mem   ON f.memory_key = mem.memory_key
GROUP BY feat.feature_category, feat.feature_name, mem.memory_layer
ORDER BY total_accesses DESC;
""".strip(),
    "Monthly Roll-up Trend": """
SELECT
    t.year,
    t.quarter,
    t.month_label AS month,
    SUM(f.access_count) AS total_accesses,
    ROUND(SUM(f.memory_kb), 2) AS total_memory_kb,
    COUNT(DISTINCT feat.feature_name) AS unique_features_used
FROM fact_feature_access f
JOIN dim_time t ON f.time_key = t.time_key
JOIN dim_feature feat ON f.feature_key = feat.feature_key
GROUP BY t.year, t.quarter, t.month_label
ORDER BY t.month_label ASC;
""".strip(),
    "Model & Engine Usage Breakdown": """
SELECT
    act.model_or_engine,
    act.action_type,
    mem.memory_layer,
    SUM(f.access_count) AS accesses,
    ROUND(SUM(f.memory_kb), 2) AS memory_kb
FROM fact_feature_access f
JOIN dim_action act ON f.action_key = act.action_key
JOIN dim_memory mem ON f.memory_key = mem.memory_key
GROUP BY act.model_or_engine, act.action_type, mem.memory_layer
ORDER BY accesses DESC;
""".strip(),
    "Peak Activity by Hour of Day": """
SELECT
    t.hour_label AS hour,
    SUM(f.access_count) AS total_accesses,
    ROUND(SUM(f.memory_kb), 2) AS memory_kb,
    COUNT(DISTINCT f.session_id) AS sessions
FROM fact_feature_access f
JOIN dim_time t ON f.time_key = t.time_key
GROUP BY t.hour, t.hour_label
ORDER BY t.hour ASC;
""".strip(),
}

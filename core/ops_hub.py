"""
Chandu AI Lab — Deep Adaptive AI Operations Hub (Parallel DAG Orchestrator)
===========================================================================
A real, thread-safe, hardware-adaptive parallel execution engine for Chandu AI Lab:
  - Hardware-Adaptive Concurrency: Reads live CPU/RAM via psutil and throttles/scales
    worker slots dynamically based on real system load.
  - Priority Queue + DAG Dependency Resolution: Tasks declare `depends_on=[task_id]`,
    stay WAITING_DEPS until parents succeed, and automatically receive parent outputs.
  - Real Task Executors (Zero Hardcoding):
      * ollama_infer      — Real local Ollama /api/chat with tokens/sec telemetry
      * olap_etl          — Real Star Schema OLAP ETL sync
      * turing_benchmark  — Real 1-Tape vs 2-Tape Turing Machine complexity run
      * automata_compile  — Real Regex -> e-NFA -> DFA -> Min-DFA pipeline
      * video_render      — Real FFmpeg HD MP4 render with live frame progress
      * pdf_report        — Real Experiments PDF report generation
      * system_audit      — Live OS CPU/RAM/Disk/Ollama/FFmpeg health audit
      * shell_task        — Real subprocess execution with stdout/stderr capture
  - Persistent SQLite History (data/warehouse/ops_hub.db) + OLAP Warehouse logging
  - Exponential-backoff Retry + Cooperative Cancellation (threading.Event)
"""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import psutil
import requests

from core.olap_warehouse import log_feature_access, run_etl
from core.runtime_mode import is_cloud_environment

OPS_DB_PATH = Path("data") / "warehouse" / "ops_hub.db"
DEFAULT_OLLAMA_BASE = "http://localhost:11434"

PRIORITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "NORMAL": 2, "LOW": 3}


@dataclass
class OpsTask:
    task_id: str
    name: str
    task_type: str
    params: Dict[str, Any]
    priority: str = "NORMAL"
    depends_on: List[str] = field(default_factory=list)
    max_retries: int = 0
    attempts: int = 0
    status: str = "QUEUED"  # QUEUED | WAITING_DEPS | RUNNING | DONE | FAILED | CANCELLED | BLOCKED
    progress: float = 0.0
    worker: str = ""
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    finished_at: Optional[float] = None
    duration_sec: float = 0.0
    logs: List[str] = field(default_factory=list)
    result: Any = None
    error: str = ""
    cancel_event: threading.Event = field(default_factory=threading.Event, repr=False)

    def to_public_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "name": self.name,
            "task_type": self.task_type,
            "priority": self.priority,
            "depends_on": list(self.depends_on),
            "attempts": self.attempts,
            "max_retries": self.max_retries,
            "status": self.status,
            "progress": round(self.progress, 3),
            "worker": self.worker,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "duration_sec": round(self.duration_sec, 2),
            "logs": list(self.logs[-40:]),
            "result": self.result,
            "error": self.error,
        }


# ---------------------------------------------------------------------------
# Live Hardware & Local Ollama Discovery (Adaptive, Zero Hardcoding)
# ---------------------------------------------------------------------------
def get_system_telemetry() -> Dict[str, Any]:
    cpu_pct = psutil.cpu_percent(interval=0.05)
    vm = psutil.virtual_memory()
    disk = psutil.disk_usage(os.getcwd())
    logical_cores = os.cpu_count() or 4
    proc = psutil.Process(os.getpid())
    proc_mb = round(proc.memory_info().rss / (1024 * 1024), 1)

    # Adaptive concurrency recommendation based on live CPU & RAM headroom
    if cpu_pct > 85 or vm.percent > 88:
        recommended_workers = 1
        load_state = "THROTTLED (High Load)"
    elif cpu_pct > 65 or vm.percent > 75:
        recommended_workers = max(2, logical_cores // 4)
        load_state = "BALANCED"
    else:
        recommended_workers = max(2, min(8, logical_cores // 2))
        load_state = "OPTIMAL"

    return {
        "cpu_pct": round(cpu_pct, 1),
        "ram_pct": round(vm.percent, 1),
        "ram_free_gb": round(vm.available / (1024 ** 3), 2),
        "ram_total_gb": round(vm.total / (1024 ** 3), 2),
        "disk_free_gb": round(disk.free / (1024 ** 3), 1),
        "logical_cores": logical_cores,
        "proc_mb": proc_mb,
        "recommended_workers": recommended_workers,
        "load_state": load_state,
    }


def discover_local_ollama_models(ollama_base: str = DEFAULT_OLLAMA_BASE) -> List[str]:
    """Dynamically query local Ollama for installed models — zero hardcoding."""
    try:
        resp = requests.get(f"{ollama_base.rstrip('/')}/api/tags", timeout=2.5)
        if resp.status_code == 200:
            models = [m.get("name", "") for m in resp.json().get("models", []) if m.get("name")]
            if models:
                return models
    except Exception:
        pass
    return []


# ---------------------------------------------------------------------------
# Real Task Executors
# ---------------------------------------------------------------------------
def _exec_ollama_infer(task: OpsTask, parent_outputs: Dict[str, Any], update_cb: Callable[[float, str], None]) -> Dict[str, Any]:
    model = str(task.params.get("model", "mistral:latest"))
    prompt = str(task.params.get("prompt", "")).strip()
    ollama_base = str(task.params.get("ollama_base", DEFAULT_OLLAMA_BASE)).rstrip("/")

    if parent_outputs:
        ctx_parts = [f"[From {pid}]: {str(val)[:1200]}" for pid, val in parent_outputs.items()]
        prompt = f"{prompt}\n\nUpstream Task Outputs:\n" + "\n\n".join(ctx_parts)

    update_cb(0.15, f"Connecting to local Ollama ({model})...")
    t0 = time.time()
    resp = requests.post(
        f"{ollama_base}/api/chat",
        json={"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False},
        timeout=180,
    )
    resp.raise_for_status()
    data = resp.json()
    elapsed = max(0.01, time.time() - t0)
    reply = data.get("message", {}).get("content", "").strip()
    eval_count = int(data.get("eval_count", len(reply.split())) or len(reply.split()))
    tps = round(eval_count / elapsed, 1)
    update_cb(1.0, f"Completed in {elapsed:.2f}s ({tps} tok/s)")
    return {"model": model, "response": reply, "tokens": eval_count, "tokens_per_sec": tps, "latency_sec": round(elapsed, 2)}


def _exec_olap_etl(task: OpsTask, parent_outputs: Dict[str, Any], update_cb: Callable[[float, str], None]) -> Dict[str, Any]:
    update_cb(0.25, "Extracting operational logs & transforming Star Schema...")
    res = run_etl()
    update_cb(1.0, f"ETL synced: {res['warehouse']['fact_feature_access']} total facts ({res['newly_loaded']} new)")
    return res


def _exec_turing_benchmark(task: OpsTask, parent_outputs: Dict[str, Any], update_cb: Callable[[float, str], None]) -> Dict[str, Any]:
    from core.turing_engine import run_deterministic
    from core.turing_presets import build_presets

    max_half = max(2, min(10, int(task.params.get("max_half_len", 6))))
    presets = build_presets()
    tm1 = presets["DTM: Palindrome Checker (1-Tape)"]
    tm2 = presets["2-Tape TM: Palindrome Checker (O(n))"]

    rows = []
    for h in range(1, max_half + 1):
        if task.cancel_event.is_set():
            raise RuntimeError("Task cancelled by user.")
        half = ("ab" * h)[:h]
        w = half + half[::-1]
        r1 = run_deterministic(tm1, w, max_steps=1500)
        r2 = run_deterministic(tm2, w, max_steps=1500)
        rows.append({"n": len(w), "input": w, "1_tape_steps": r1["steps"], "2_tape_steps": r2["steps"], "speedup": round(r1["steps"] / max(1, r2["steps"]), 2)})
        update_cb(h / float(max_half), f"Benchmarked length n={len(w)}: 1-Tape={r1['steps']} vs 2-Tape={r2['steps']} steps")

    return {"benchmark": rows, "max_speedup": max(r["speedup"] for r in rows)}


def _exec_automata_compile(task: OpsTask, parent_outputs: Dict[str, Any], update_cb: Callable[[float, str], None]) -> Dict[str, Any]:
    from core.automata_engine import minimize_dfa, nfa_to_dfa, regex_to_nfa, simulate_dfa

    regex = str(task.params.get("regex", "(a|b)*abb"))
    test_str = str(task.params.get("test_str", "aabb"))
    update_cb(0.25, f"Thompson ε-NFA for '{regex}'...")
    nfa = regex_to_nfa(regex)
    update_cb(0.55, f"Subset Construction ({len(nfa['states'])} NFA states)...")
    dfa = nfa_to_dfa(nfa)
    update_cb(0.80, f"Minimizing DFA ({len(dfa['states'])} DFA states)...")
    mdfa = minimize_dfa(dfa)
    sim = simulate_dfa(mdfa, test_str)
    update_cb(1.0, f"Compiled: {len(nfa['states'])}→{len(dfa['states'])}→{len(mdfa['states'])} states | '{test_str}' -> {'ACCEPT' if sim['accepted'] else 'REJECT'}")
    return {
        "regex": regex,
        "test_str": test_str,
        "nfa_states": len(nfa["states"]),
        "dfa_states": len(dfa["states"]),
        "min_dfa_states": len(mdfa["states"]),
        "accepted": sim["accepted"],
    }


def _exec_video_render(task: OpsTask, parent_outputs: Dict[str, Any], update_cb: Callable[[float, str], None]) -> Dict[str, Any]:
    from core.video_engine import generate_storyboard_ollama, render_mp4_video

    topic = str(task.params.get("topic", "Chandu AI Lab Parallel Video"))
    theme = str(task.params.get("theme", "Chandu Gold Dark"))
    num_scenes = max(2, min(6, int(task.params.get("num_scenes", 3))))
    res_tuple = tuple(task.params.get("resolution", (1280, 720)))

    update_cb(0.10, f"Generating {num_scenes}-scene storyboard for '{topic}'...")
    scenes, src = generate_storyboard_ollama(topic, num_scenes=num_scenes)

    if parent_outputs:
        # Inject real upstream DAG summary into the final scene!
        first_out = next(iter(parent_outputs.values()))
        snippet = str(first_out)[:160]
        scenes[-1]["body"] = snippet

    meta = render_mp4_video(
        scenes=scenes,
        title=topic[:40],
        theme_name=theme,
        resolution=res_tuple,
        fps=int(task.params.get("fps", 24)),
        seconds_per_scene=float(task.params.get("sec_per_scene", 2.5)),
        progress_callback=lambda p, msg: update_cb(0.15 + 0.85 * p, msg),
    )
    return {"storyboard_source": src, **meta}


def _exec_pdf_report(task: OpsTask, parent_outputs: Dict[str, Any], update_cb: Callable[[float, str], None]) -> Dict[str, Any]:
    from chandu_lab.experiment_tracker import list_experiments
    from core.pdf_report import build_experiments_pdf

    update_cb(0.30, "Loading logged experiments...")
    exps = list_experiments()
    out_dir = Path("tool_outputs") / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"experiments-{datetime.now().strftime('%Y%m%d-%H%M%S')}.pdf"
    pdf_bytes = build_experiments_pdf(exps, analysis_text=str(parent_outputs) if parent_outputs else "")
    out_path.write_bytes(pdf_bytes)
    update_cb(1.0, f"Saved PDF report ({len(pdf_bytes)} bytes) with {len(exps)} runs.")
    return {"path": str(out_path), "experiments": len(exps), "bytes": len(pdf_bytes)}


def _exec_system_audit(task: OpsTask, parent_outputs: Dict[str, Any], update_cb: Callable[[float, str], None]) -> Dict[str, Any]:
    update_cb(0.30, "Probing CPU, RAM, Disk, FFmpeg, and Ollama...")
    tel = get_system_telemetry()
    models = discover_local_ollama_models()
    ffmpeg_ok = bool(shutil.which("ffmpeg"))
    update_cb(1.0, f"Audit complete: CPU {tel['cpu_pct']}% | RAM {tel['ram_pct']}% | {len(models)} Ollama models")
    return {**tel, "ffmpeg_available": ffmpeg_ok, "ollama_models": models}


def _exec_shell_task(task: OpsTask, parent_outputs: Dict[str, Any], update_cb: Callable[[float, str], None]) -> Dict[str, Any]:
    cmd = str(task.params.get("command", "")).strip()
    if not cmd:
        raise ValueError("Empty command.")
    update_cb(0.20, f"Executing: {cmd[:80]}")
    res = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=120)
    update_cb(1.0, f"Exited with code {res.returncode}")
    if res.returncode != 0:
        raise RuntimeError(f"Exit {res.returncode}: {(res.stderr or res.stdout)[-400:]}")
    return {"returncode": res.returncode, "stdout": res.stdout[-2500:], "stderr": res.stderr[-500:]}


TASK_EXECUTORS: Dict[str, Callable] = {
    "ollama_infer": _exec_ollama_infer,
    "olap_etl": _exec_olap_etl,
    "turing_benchmark": _exec_turing_benchmark,
    "automata_compile": _exec_automata_compile,
    "video_render": _exec_video_render,
    "pdf_report": _exec_pdf_report,
    "system_audit": _exec_system_audit,
    "shell_task": _exec_shell_task,
}


# ---------------------------------------------------------------------------
# Adaptive Parallel DAG Orchestrator with SQLite Persistence
# ---------------------------------------------------------------------------
class AIOperationsHub:
    def __init__(self, max_workers: Optional[int] = None, db_path: Path = OPS_DB_PATH):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self.adaptive_mode = True
        tel = get_system_telemetry()
        self.max_workers = max_workers or tel["recommended_workers"]
        self._pool = ThreadPoolExecutor(max_workers=max(2, min(12, self.max_workers)), thread_name_prefix="OpsWorker")
        self.tasks: Dict[str, OpsTask] = {}
        self._init_db()
        self._load_recent_history()

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ops_tasks (
                    task_id      TEXT PRIMARY KEY,
                    name         TEXT NOT NULL,
                    task_type    TEXT NOT NULL,
                    priority     TEXT NOT NULL,
                    depends_on   TEXT NOT NULL,
                    status       TEXT NOT NULL,
                    progress     REAL NOT NULL,
                    worker       TEXT,
                    created_at   REAL NOT NULL,
                    started_at   REAL,
                    finished_at  REAL,
                    duration_sec REAL NOT NULL,
                    result_json  TEXT,
                    error        TEXT,
                    logs_json    TEXT
                )
                """
            )

    def _persist_task(self, task: OpsTask) -> None:
        try:
            res_str = json.dumps(task.result, default=str)[:8000] if task.result is not None else None
            logs_str = json.dumps(task.logs[-40:])
            with self._conn() as conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO ops_tasks (
                        task_id, name, task_type, priority, depends_on, status, progress,
                        worker, created_at, started_at, finished_at, duration_sec,
                        result_json, error, logs_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        task.task_id, task.name, task.task_type, task.priority,
                        json.dumps(task.depends_on), task.status, task.progress,
                        task.worker, task.created_at, task.started_at, task.finished_at,
                        task.duration_sec, res_str, task.error, logs_str,
                    ),
                )
        except Exception:
            pass

    def _load_recent_history(self, limit: int = 50) -> None:
        with self._conn() as conn:
            rows = conn.execute("SELECT * FROM ops_tasks ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        for r in reversed(rows):
            status = r["status"]
            if status in ("RUNNING", "QUEUED", "WAITING_DEPS"):
                status = "CANCELLED"
            t = OpsTask(
                task_id=r["task_id"],
                name=r["name"],
                task_type=r["task_type"],
                params={},
                priority=r["priority"],
                depends_on=json.loads(r["depends_on"] or "[]"),
                status=status,
                progress=float(r["progress"] or 0.0),
                worker=r["worker"] or "",
                created_at=float(r["created_at"]),
                started_at=r["started_at"],
                finished_at=r["finished_at"],
                duration_sec=float(r["duration_sec"] or 0.0),
                logs=json.loads(r["logs_json"] or "[]"),
                result=json.loads(r["result_json"]) if r["result_json"] else None,
                error=r["error"] or "",
            )
            self.tasks[t.task_id] = t

    def set_max_workers(self, n: int) -> None:
        with self._lock:
            n = max(1, min(12, int(n)))
            if n != self.max_workers:
                self.max_workers = n
                self._pool = ThreadPoolExecutor(max_workers=n, thread_name_prefix="OpsWorker")

    def submit_task(
        self,
        name: str,
        task_type: str,
        params: Optional[Dict[str, Any]] = None,
        priority: str = "NORMAL",
        depends_on: Optional[List[str]] = None,
        max_retries: int = 0,
    ) -> OpsTask:
        if task_type not in TASK_EXECUTORS:
            raise ValueError(f"Unknown task_type: {task_type}")
        if is_cloud_environment() and task_type in ("shell_task", "ollama_infer"):
            raise PermissionError(f"Task type '{task_type}' is disabled on public Cloud Showcase.")
        tid = f"T-{uuid.uuid4().hex[:6].upper()}"
        deps = list(depends_on or [])
        task = OpsTask(
            task_id=tid,
            name=name,
            task_type=task_type,
            params=dict(params or {}),
            priority=priority if priority in PRIORITY_ORDER else "NORMAL",
            depends_on=deps,
            max_retries=max(0, int(max_retries)),
            status="WAITING_DEPS" if deps else "QUEUED",
        )
        task.logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] Submitted ({task.priority}) — {task.task_type}")
        with self._lock:
            self.tasks[tid] = task
            self._persist_task(task)
        self._schedule_ready_tasks()
        return task

    def _effective_concurrency_limit(self) -> int:
        if not self.adaptive_mode:
            return self.max_workers
        tel = get_system_telemetry()
        return min(self.max_workers, max(1, tel["recommended_workers"]))

    def _schedule_ready_tasks(self) -> None:
        with self._lock:
            running_cnt = sum(1 for t in self.tasks.values() if t.status == "RUNNING")
            limit = self._effective_concurrency_limit()

            # Promote WAITING_DEPS tasks whose parents finished
            for t in self.tasks.values():
                if t.status != "WAITING_DEPS":
                    continue
                parent_states = [self.tasks[pid].status for pid in t.depends_on if pid in self.tasks]
                if any(st in ("FAILED", "CANCELLED", "BLOCKED") for st in parent_states):
                    t.status = "BLOCKED"
                    t.error = "Upstream dependency failed or was cancelled."
                    t.logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] BLOCKED due to upstream failure.")
                    self._persist_task(t)
                elif all(st == "DONE" for st in parent_states):
                    t.status = "QUEUED"
                    t.logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] Dependencies satisfied -> QUEUED.")
                    self._persist_task(t)

            # Dispatch highest-priority QUEUED tasks up to adaptive limit
            queued = sorted(
                [t for t in self.tasks.values() if t.status == "QUEUED"],
                key=lambda x: (PRIORITY_ORDER.get(x.priority, 2), x.created_at),
            )
            for t in queued:
                if running_cnt >= limit:
                    break
                t.status = "RUNNING"
                t.started_at = time.time()
                running_cnt += 1
                self._persist_task(t)
                self._pool.submit(self._run_worker, t.task_id)

    def _run_worker(self, task_id: str) -> None:
        task = self.tasks[task_id]
        task.worker = threading.current_thread().name
        executor_fn = TASK_EXECUTORS[task.task_type]

        def update_cb(prog: float, msg: str) -> None:
            with self._lock:
                task.progress = max(0.0, min(1.0, float(prog)))
                if msg:
                    task.logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")

        parent_outputs = {
            pid: self.tasks[pid].result
            for pid in task.depends_on
            if pid in self.tasks and self.tasks[pid].result is not None
        }

        while True:
            if task.cancel_event.is_set():
                with self._lock:
                    task.status = "CANCELLED"
                    task.finished_at = time.time()
                    task.duration_sec = task.finished_at - (task.started_at or task.created_at)
                    task.logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] Cancelled.")
                    self._persist_task(task)
                break

            task.attempts += 1
            try:
                out = executor_fn(task, parent_outputs, update_cb)
                with self._lock:
                    task.result = out
                    task.progress = 1.0
                    task.status = "DONE"
                    task.finished_at = time.time()
                    task.duration_sec = task.finished_at - (task.started_at or task.created_at)
                    self._persist_task(task)
                try:
                    log_feature_access(
                        feature_name="AI Operations Hub",
                        action_type=f"worker_{task.task_type}",
                        session_id="ops_hub",
                        duration_sec=task.duration_sec,
                        model_or_engine=task.worker,
                        status="success",
                        details=f"{task.task_id}: {task.name}",
                    )
                except Exception:
                    pass
                break
            except Exception as exc:
                if task.attempts <= task.max_retries and not task.cancel_event.is_set():
                    backoff = 0.5 * (2 ** (task.attempts - 1))
                    update_cb(0.0, f"Attempt {task.attempts} failed ({exc}). Retrying in {backoff:.1f}s...")
                    time.sleep(backoff)
                    continue
                with self._lock:
                    task.error = str(exc)
                    task.status = "CANCELLED" if task.cancel_event.is_set() else "FAILED"
                    task.finished_at = time.time()
                    task.duration_sec = task.finished_at - (task.started_at or task.created_at)
                    task.logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] ERROR: {exc}")
                    self._persist_task(task)
                break

        self._schedule_ready_tasks()

    def cancel_task(self, task_id: str) -> bool:
        with self._lock:
            t = self.tasks.get(task_id)
            if not t:
                return False
            t.cancel_event.set()
            if t.status in ("QUEUED", "WAITING_DEPS"):
                t.status = "CANCELLED"
                t.finished_at = time.time()
                self._persist_task(t)
        self._schedule_ready_tasks()
        return True

    def retry_task(self, task_id: str) -> Optional[OpsTask]:
        with self._lock:
            old = self.tasks.get(task_id)
            if not old or not old.params:
                return None
        return self.submit_task(
            name=f"{old.name} (Retry)",
            task_type=old.task_type,
            params=old.params,
            priority=old.priority,
            max_retries=old.max_retries,
        )

    def clear_completed(self) -> int:
        with self._lock:
            to_del = [tid for tid, t in self.tasks.items() if t.status in ("DONE", "FAILED", "CANCELLED", "BLOCKED")]
            for tid in to_del:
                del self.tasks[tid]
            with self._conn() as conn:
                conn.execute("DELETE FROM ops_tasks WHERE status IN ('DONE', 'FAILED', 'CANCELLED', 'BLOCKED')")
            return len(to_del)

    def snapshot(self) -> List[Dict[str, Any]]:
        with self._lock:
            items = sorted(self.tasks.values(), key=lambda t: t.created_at, reverse=True)
            return [t.to_public_dict() for t in items]

    def summary(self) -> Dict[str, Any]:
        snaps = self.snapshot()
        counts = {"RUNNING": 0, "QUEUED": 0, "WAITING_DEPS": 0, "DONE": 0, "FAILED": 0, "CANCELLED": 0, "BLOCKED": 0}
        durs = []
        for s in snaps:
            counts[s["status"]] = counts.get(s["status"], 0) + 1
            if s["status"] == "DONE" and s["duration_sec"] > 0:
                durs.append(s["duration_sec"])
        return {
            "total": len(snaps),
            "counts": counts,
            "avg_duration": round(sum(durs) / len(durs), 2) if durs else 0.0,
            "max_workers": self.max_workers,
            "effective_workers": self._effective_concurrency_limit(),
            "adaptive_mode": self.adaptive_mode,
        }

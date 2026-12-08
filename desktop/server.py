"""
CK LABS — Native Desktop App FastAPI Backend
============================================
Powers all 6 native Desktop AI Lab modules with zero Streamlit reruns:
  1. Studio Overview & Hardware Telemetry (GPU + 24-Core CPU)
  2. Game Lab Editor (3D & 2D projects + real-time disk save)
  3. Local AI Models (Direct Ollama localhost GPU inference)
  4. Heavy Computation (PyTorch, Numba JIT, Multi-Core Pool)
  5. File & Project Management (Workspace explorer + inline editor + VS Code)
  6. Offline Mode & Optional Web Dashboard Sync (Streamlit + OLAP Warehouse ETL)
"""

from __future__ import annotations

import datetime
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Body, FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, Response

from core.compute_engine import _no_window_flags, compute_manager, get_hardware_telemetry
from core.game_lab_engine import (
    PROJECTS_ROOT,
    delete_project,
    list_projects,
    load_project,
    save_project,
)
from core.game_lab_runtime import build_engine_html, export_playable_html
from core.game_lab_templates import TEMPLATE_CATALOG, build_template_project
from core.olap_warehouse import get_warehouse_summary, log_feature_access, run_etl
from desktop.routers_modules import router as modules_router


WORKSPACE_ROOT = Path(os.getcwd()).resolve()
UI_HTML_PATH = WORKSPACE_ROOT / "desktop" / "ui" / "index.html"
UI_JS_PATH = WORKSPACE_ROOT / "desktop" / "ui" / "app.js"
STATE_FILE = WORKSPACE_ROOT / "data" / "desktop_state.json"
OLLAMA_BASE = "http://127.0.0.1:11434"

app = FastAPI(title="CK Labs Desktop Engine", version="2.0.0")
app.include_router(modules_router)
_WEB_DASHBOARD_PROC: Optional[subprocess.Popen] = None


def _load_state() -> Dict[str, Any]:
    default = {
        "offline_mode": True,
        "web_dashboard_port": 8501,
        "last_sync_at": "",
    }
    if not STATE_FILE.exists():
        return default
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            default.update(data)
    except Exception:
        pass
    return default


def _save_state(state: Dict[str, Any]) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")


def _web_dashboard_running() -> bool:
    global _WEB_DASHBOARD_PROC
    if _WEB_DASHBOARD_PROC is None:
        return False
    return _WEB_DASHBOARD_PROC.poll() is None


def _ensure_seed_project() -> None:
    if not list_projects():
        proj = build_template_project("3D Cyber Parkour", "3D Cyber Parkour")
        save_project(proj)


@app.get("/", response_class=HTMLResponse)
def index_page() -> HTMLResponse:
    if not UI_HTML_PATH.exists():
        return HTMLResponse("<h1>CK Labs Desktop UI missing: desktop/ui/index.html</h1>", status_code=404)
    return HTMLResponse(UI_HTML_PATH.read_text(encoding="utf-8"))


@app.get("/static/app.js")
def static_app_js() -> Response:
    if not UI_JS_PATH.exists():
        return Response("console.warn('app.js missing');", media_type="application/javascript", status_code=404)
    return Response(UI_JS_PATH.read_text(encoding="utf-8"), media_type="application/javascript")


# ── Telemetry & Hardware ────────────────────────────────────────────────────
@app.get("/api/telemetry")
def api_telemetry() -> Dict[str, Any]:
    state = _load_state()
    tel = get_hardware_telemetry()
    projs = list_projects()
    return {
        "telemetry": tel,
        "offline_mode": bool(state.get("offline_mode", True)),
        "web_dashboard_running": _web_dashboard_running(),
        "web_dashboard_port": int(state.get("web_dashboard_port", 8501)),
        "last_sync_at": state.get("last_sync_at", ""),
        "project_count": len(projs),
        "compute_jobs_count": len(compute_manager.list_jobs()),
    }


# ── Game Lab Editor (3D & 2D) ───────────────────────────────────────────────
@app.get("/api/games/templates")
def api_game_templates() -> Dict[str, Any]:
    return {"templates": TEMPLATE_CATALOG}


@app.get("/api/games/projects")
def api_game_projects() -> Dict[str, Any]:
    _ensure_seed_project()
    return {"projects": list_projects()}


@app.post("/api/games/projects")
def api_create_game_project(payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
    template = str(payload.get("template") or "3D Cyber Parkour")
    name = str(payload.get("name") or template).strip() or template
    proj = build_template_project(template, name)
    if payload.get("mode"):
        mode_val = str(payload["mode"]).upper()
        proj["mode"] = mode_val
        for sc in proj.get("scenes", []):
            sc["mode"] = mode_val
    save_project(proj)
    log_feature_access("Game Lab Engine", "desktop_create_project", details=f"{name} ({template})")
    return {"project": proj}


@app.get("/api/games/projects/{slug}")
def api_get_game_project(slug: str) -> Dict[str, Any]:
    try:
        return {"project": load_project(slug)}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Project not found: {slug}")


@app.put("/api/games/projects/{slug}")
def api_save_game_project(slug: str, payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
    proj = payload.get("project") if "project" in payload else payload
    if not isinstance(proj, dict) or "scenes" not in proj:
        raise HTTPException(status_code=400, detail="Invalid project JSON")
    proj["slug"] = slug
    path = save_project(proj)
    return {"saved": True, "path": str(path), "updated_at": proj.get("updated_at", "")}


@app.delete("/api/games/projects/{slug}")
def api_delete_game_project(slug: str) -> Dict[str, Any]:
    ok = delete_project(slug)
    return {"deleted": ok}


@app.get("/api/games/viewport/{slug}", response_class=HTMLResponse)
def api_game_viewport(slug: str) -> HTMLResponse:
    _ensure_seed_project()
    try:
        proj = load_project(slug)
    except FileNotFoundError:
        proj = build_template_project("3D Cyber Parkour", "3D Cyber Parkour")
        save_project(proj)
    html = build_engine_html(proj, standalone=False)
    # Inject Ctrl+S direct disk save bridge for desktop workflow
    bridge = (
        "<script>"
        "window.addEventListener('keydown', function(e){"
        "  if((e.ctrlKey||e.metaKey) && e.key.toLowerCase()==='s'){"
        "    e.preventDefault();"
        "    const b=document.getElementById('btnCopyJson'); if(b) b.click();"
        "  }"
        "});"
        "</script></body>"
    )
    return HTMLResponse(html.replace("</body>", bridge))


@app.get("/api/games/export/{slug}")
def api_export_game_html(slug: str) -> Response:
    try:
        proj = load_project(slug)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Project not found")
    html = export_playable_html(proj)
    return Response(
        content=html,
        media_type="text/html",
        headers={"Content-Disposition": f'attachment; filename="{slug}_playable.html"'},
    )


# ── Local AI Models (Ollama Local GPU) ──────────────────────────────────────
@app.get("/api/ai/models")
def api_ai_models() -> Dict[str, Any]:
    try:
        req = urllib.request.Request(f"{OLLAMA_BASE}/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=2.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        models = [
            {
                "name": m.get("name", ""),
                "size_gb": round(float(m.get("size", 0)) / (1024 ** 3), 2),
                "modified_at": m.get("modified_at", ""),
            }
            for m in data.get("models", [])
            if m.get("name")
        ]
        return {"ollama_online": True, "models": models}
    except Exception as exc:
        return {"ollama_online": False, "models": [], "error": str(exc)}


@app.post("/api/ai/chat")
def api_ai_chat(payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
    model = str(payload.get("model") or "").strip()
    prompt = str(payload.get("prompt") or "").strip()
    sys_prompt = str(payload.get("system_prompt") or "You are CK Labs Local AI Assistant running offline on local GPU hardware.")
    temp = float(payload.get("temperature", 0.35))
    if not model or not prompt:
        raise HTTPException(status_code=400, detail="Both 'model' and 'prompt' are required")

    body = json.dumps(
        {
            "model": model,
            "prompt": prompt,
            "system": sys_prompt,
            "stream": False,
            "options": {"temperature": temp},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{OLLAMA_BASE}/api/generate",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=120.0) as resp:
            out = json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise HTTPException(status_code=503, detail=f"Ollama local server unreachable: {exc}")
    elapsed = max(0.01, time.perf_counter() - t0)
    eval_cnt = int(out.get("eval_count", 0) or 0)
    tps = round(eval_cnt / elapsed, 1) if eval_cnt else 0.0
    log_feature_access("Brain", "desktop_ollama_chat", duration_sec=elapsed, model_or_engine=model)
    return {
        "reply": out.get("response", ""),
        "model": model,
        "elapsed_sec": round(elapsed, 2),
        "eval_count": eval_cnt,
        "tok_per_sec": tps,
    }


# ── Heavy Computation (GPU + 24-Core CPU) ───────────────────────────────────
@app.get("/api/compute/capabilities")
def api_compute_capabilities() -> Dict[str, Any]:
    return compute_manager.get_capabilities()


@app.get("/api/compute/jobs")
def api_compute_jobs() -> Dict[str, Any]:
    return {"jobs": compute_manager.list_jobs()}


@app.post("/api/compute/run")
def api_compute_run(payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
    workload = str(payload.get("workload") or "matrix_gemm")
    params = payload.get("params") or {}
    try:
        job = compute_manager.submit_job(workload, params)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    log_feature_access("AI Operations Hub", "desktop_heavy_compute", model_or_engine=workload)
    return {"job": job}


# ── File & Project Management ───────────────────────────────────────────────
@app.get("/api/files/list")
def api_list_files(path: Optional[str] = None) -> Dict[str, Any]:
    target = Path(path).resolve() if isinstance(path, str) and path.strip() else WORKSPACE_ROOT
    if not target.exists() or not target.is_dir():
        target = WORKSPACE_ROOT
    entries: List[Dict[str, Any]] = []
    try:
        for item in sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
            if item.name.startswith(".") and item.name not in (".github",):
                continue
            try:
                st_info = item.stat()
                entries.append(
                    {
                        "name": item.name,
                        "path": str(item),
                        "is_dir": item.is_dir(),
                        "size_kb": round(st_info.st_size / 1024.0, 2) if not item.is_dir() else 0.0,
                        "ext": item.suffix.lower(),
                    }
                )
            except OSError:
                continue
    except PermissionError:
        raise HTTPException(status_code=403, detail="Permission denied")

    return {
        "current_path": str(target),
        "parent_path": str(target.parent) if target.parent != target else str(target),
        "shortcuts": {
            "Workspace": str(WORKSPACE_ROOT),
            "Game Projects": str((WORKSPACE_ROOT / PROJECTS_ROOT).resolve()),
            "Data": str((WORKSPACE_ROOT / "data").resolve()),
            "Desktop": str(Path.home() / "Desktop"),
        },
        "entries": entries[:300],
    }


@app.get("/api/files/read")
def api_read_file(path: str = Query(...)) -> Dict[str, Any]:
    fp = Path(path).resolve()
    if not fp.exists() or not fp.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    if fp.stat().st_size > 600_000:
        raise HTTPException(status_code=413, detail="File larger than 600 KB preview limit")
    return {"path": str(fp), "name": fp.name, "content": fp.read_text(encoding="utf-8", errors="replace")}


@app.post("/api/files/write")
def api_write_file(payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
    path = payload.get("path")
    content = payload.get("content", "")
    if not path:
        raise HTTPException(status_code=400, detail="Missing 'path'")
    fp = Path(path).resolve()
    fp.parent.mkdir(parents=True, exist_ok=True)
    fp.write_text(str(content), encoding="utf-8")
    return {"saved": True, "path": str(fp)}


@app.post("/api/files/open_os")
def api_open_os(payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
    path = str(payload.get("path") or WORKSPACE_ROOT)
    mode = str(payload.get("mode") or "explorer")
    try:
        if mode == "vscode":
            subprocess.Popen(f'code "{path}"', shell=True, creationflags=_no_window_flags())
        else:
            if os.name == "nt":
                os.startfile(path)
            else:
                subprocess.Popen(["xdg-open", path])
        return {"opened": True, "path": path}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# ── Offline Mode & Optional Web Dashboard Sync ──────────────────────────────
@app.get("/api/sync/state")
def api_sync_state() -> Dict[str, Any]:
    state = _load_state()
    port = int(state.get("web_dashboard_port", 8501))
    return {
        "offline_mode": bool(state.get("offline_mode", True)),
        "web_dashboard_running": _web_dashboard_running(),
        "web_dashboard_port": port,
        "web_dashboard_url": f"http://localhost:{port}",
        "last_sync_at": state.get("last_sync_at", ""),
        "olap_summary": get_warehouse_summary(),
    }


@app.post("/api/sync/offline")
def api_set_offline(payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
    state = _load_state()
    state["offline_mode"] = bool(payload.get("offline_mode", True))
    _save_state(state)
    return {"offline_mode": state["offline_mode"]}


@app.post("/api/sync/web_dashboard")
def api_web_dashboard_action(payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
    global _WEB_DASHBOARD_PROC
    action = str(payload.get("action") or "sync_olap")
    state = _load_state()
    port = int(payload.get("port") or state.get("web_dashboard_port", 8501))
    state["web_dashboard_port"] = port

    if action == "start":
        if not _web_dashboard_running():
            _WEB_DASHBOARD_PROC = subprocess.Popen(
                [sys.executable, "-m", "streamlit", "run", "lab_app.py", "--server.headless", "true", "--server.port", str(port)],
                cwd=str(WORKSPACE_ROOT),
                creationflags=_no_window_flags(),
            )
    elif action == "stop":
        if _WEB_DASHBOARD_PROC is not None and _web_dashboard_running():
            _WEB_DASHBOARD_PROC.terminate()
            _WEB_DASHBOARD_PROC = None
    elif action == "sync_olap":
        res = run_etl()
        state["last_sync_at"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        _save_state(state)
        return {"synced": True, "etl": res, "state": api_sync_state()}

    _save_state(state)
    return {"ok": True, "state": api_sync_state()}

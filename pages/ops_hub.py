"""
Chandu AI Lab — AI Operations Hub (Live Mission Control & Parallel DAG Orchestrator)
====================================================================================
Persistent background worker pool with hardware-adaptive concurrency, real-time
@st.fragment polling, Parallel Multi-Model LLM Fan-Out, Multi-Stage DAG Pipelines,
and an SVG Parallel Worker Gantt Timeline.
"""

from __future__ import annotations

import json
import time
from datetime import datetime
from typing import Any, Dict, List

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from core.ops_hub import (
    AIOperationsHub,
    PRIORITY_ORDER,
    discover_local_ollama_models,
    get_system_telemetry,
)
from core.runtime_mode import is_showcase_mode


@st.cache_resource
def get_ops_hub() -> AIOperationsHub:
    """Singleton persistent orchestrator — keeps running jobs even while switching pages."""
    return AIOperationsHub()


def _render_gantt_svg(tasks: List[Dict[str, Any]]) -> None:
    """Render a real wall-clock SVG Parallel Gantt Chart showing concurrent worker overlap."""
    timed = [t for t in tasks if t.get("started_at")]
    if not timed:
        st.info("Launch a parallel batch or DAG pipeline to see live worker overlap on the Gantt timeline.")
        return

    timed = timed[:18]
    now = time.time()
    t_min = min(t["started_at"] for t in timed)
    t_max = max((t["finished_at"] or now) for t in timed)
    span = max(0.5, t_max - t_min)

    W = 860
    row_h = 30
    pad_l = 210
    pad_r = 24
    chart_w = W - pad_l - pad_r
    H = max(140, len(timed) * row_h + 52)

    status_col = {
        "RUNNING": "#f3c63f",
        "DONE": "#4ade80",
        "FAILED": "#f87171",
        "CANCELLED": "#94a3b8",
        "BLOCKED": "#fb923c",
    }

    rows_svg = []
    # Vertical grid lines
    for gi in range(5):
        gx = pad_l + (chart_w * gi) / 4.0
        sec_lbl = f"+{(span * gi / 4.0):.1f}s"
        rows_svg.append(
            f'<line x1="{gx:.1f}" y1="24" x2="{gx:.1f}" y2="{H - 18}" stroke="#1e293b" stroke-width="1" />'
            f'<text x="{gx:.1f}" y="16" fill="#64748b" font-size="10" text-anchor="middle">{sec_lbl}</text>'
        )

    for idx, t in enumerate(timed):
        y = 32 + idx * row_h
        s_t = t["started_at"]
        e_t = t["finished_at"] or now
        x0 = pad_l + ((s_t - t_min) / span) * chart_w
        bw = max(6.0, ((e_t - s_t) / span) * chart_w)
        col = status_col.get(t["status"], "#60a5fa")
        lbl = f"{t['task_id']} · {t['name'][:20]}"
        worker_lbl = f"{t['worker'] or 'pool'} ({t['duration_sec']}s)"
        rows_svg.append(
            f'<text x="10" y="{y + 15}" fill="#cbd5e1" font-size="10.5" font-weight="600">{lbl}</text>'
            f'<rect x="{x0:.1f}" y="{y + 3}" width="{bw:.1f}" height="18" rx="5" fill="{col}" fill-opacity="0.88" />'
            f'<text x="{min(W - 95, x0 + bw + 6):.1f}" y="{y + 15}" fill="#94a3b8" font-size="9.5">{worker_lbl}</text>'
        )

    components.html(
        f'<div style="background:#101624; border:1px solid #243047; border-radius:14px; padding:10px;">'
        f'<svg viewBox="0 0 {W} {H}" style="width:100%; height:auto;">{"".join(rows_svg)}</svg></div>',
        height=min(520, H + 26),
        scrolling=True,
    )


def _render_live_monitor(hub: AIOperationsHub, stat_card) -> None:
    tel = get_system_telemetry()
    summ = hub.summary()
    cnt = summ["counts"]
    tasks = hub.snapshot()

    # Hardware & Adaptive Scheduler Strip
    load_color = "#4ade80" if tel["load_state"] == "OPTIMAL" else ("#facc15" if tel["load_state"] == "BALANCED" else "#f87171")
    st.markdown(
        f"""
        <div style="background:#141b2b; border:1px solid #243047; border-radius:12px; padding:10px 14px;
                    display:flex; flex-wrap:wrap; gap:16px; align-items:center; font-size:12.5px; color:#cbd5e1; margin-bottom:12px;">
          <span style="color:{load_color}; font-weight:800;">● {tel['load_state']}</span>
          <span>CPU: <b>{tel['cpu_pct']}%</b> ({tel['logical_cores']} cores)</span>
          <span>RAM: <b>{tel['ram_pct']}%</b> ({tel['ram_free_gb']} GB free)</span>
          <span>App RSS: <b>{tel['proc_mb']} MB</b></span>
          <span>Adaptive Workers: <b style="color:#f3c63f;">{cnt['RUNNING']} / {summ['effective_workers']}</b> (Pool Max {summ['max_workers']})</span>
          <span style="margin-left:auto; color:#94a3b8;">{datetime.now().strftime('%H:%M:%S')}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        stat_card("Running Now", str(cnt["RUNNING"]), color="#f29900")
    with k2:
        stat_card("Queued / Waiting", str(cnt["QUEUED"] + cnt["WAITING_DEPS"]), color="#1a73e8")
    with k3:
        stat_card("Completed", str(cnt["DONE"]), color="#00897b")
    with k4:
        stat_card("Avg Duration", f"{summ['avg_duration']}s", color="#7c4dff")

    st.markdown("")
    if not tasks:
        st.info("No operations queued yet. Launch parallel jobs or a multi-stage DAG in the **Parallel Launcher & DAG** tab!")
        return

    status_badge = {
        "RUNNING": "🟡 RUNNING",
        "QUEUED": "🔵 QUEUED",
        "WAITING_DEPS": "🟣 WAITING DEPS",
        "DONE": "🟢 DONE",
        "FAILED": "🔴 FAILED",
        "CANCELLED": "⚪ CANCELLED",
        "BLOCKED": "🟠 BLOCKED",
    }

    for t in tasks[:20]:
        tid = t["task_id"]
        badge = status_badge.get(t["status"], t["status"])
        deps_txt = f" | depends_on: {', '.join(t['depends_on'])}" if t["depends_on"] else ""
        header = f"{badge}  •  `{tid}`  **{t['name']}**  [{t['priority']}]  ({t['duration_sec']}s{deps_txt})"
        with st.expander(header, expanded=(t["status"] in ("RUNNING", "FAILED"))):
            p_col, act_col = st.columns([3.0, 1.2])
            with p_col:
                st.progress(t["progress"], text=f"Worker: {t['worker'] or 'unassigned'} • Type: {t['task_type']} • {int(t['progress'] * 100)}%")
            with act_col:
                ac1, ac2 = st.columns(2)
                if t["status"] in ("RUNNING", "QUEUED", "WAITING_DEPS"):
                    if ac1.button("Cancel", key=f"ops_can_{tid}", use_container_width=True):
                        hub.cancel_task(tid)
                        st.rerun()
                if t["status"] in ("DONE", "FAILED", "CANCELLED"):
                    if ac2.button("Retry", key=f"ops_ret_{tid}", use_container_width=True):
                        hub.retry_task(tid)
                        st.rerun()

            if t["error"]:
                st.error(t["error"])
            if t["logs"]:
                st.code("\n".join(t["logs"][-10:]), language="text")
            if t["result"] is not None:
                if isinstance(t["result"], dict) and "response" in t["result"]:
                    st.markdown(f"**Model Output ({t['result'].get('model', '')} • {t['result'].get('tokens_per_sec', 0)} tok/s):**")
                    st.markdown(t["result"]["response"])
                else:
                    st.json(t["result"])


def show_ops_hub_page(page_header, stat_card):
    page_header(
        "Ops",
        "AI Operations Hub",
        "Adaptive Parallel Task Orchestrator, Multi-Stage DAG Scheduler & Real-Time Worker Mission Control",
    )

    hub = get_ops_hub()

    # Top Scheduler Configuration Bar
    sc1, sc2, sc3, sc4 = st.columns([1.2, 1.3, 1.2, 1.1])
    with sc1:
        adaptive = st.toggle("Hardware-Adaptive Concurrency", value=hub.adaptive_mode)
        hub.adaptive_mode = adaptive
    with sc2:
        new_max = st.slider("Max Worker Threads", 1, 10, hub.max_workers)
        if new_max != hub.max_workers:
            hub.set_max_workers(new_max)
    with sc3:
        live_poll = st.toggle("Live Auto-Refresh (1.5s)", value=True)
    with sc4:
        if st.button("Clear Finished Jobs", use_container_width=True):
            removed = hub.clear_completed()
            st.toast(f"Cleared {removed} completed job(s).")
            st.rerun()

    tab_live, tab_launch, tab_gantt = st.tabs([
        "Live Mission Control",
        "Parallel Launcher & DAG Builder",
        "Parallel Gantt & SQLite History",
    ])

    # =========================================================================
    # TAB 1: LIVE MISSION CONTROL (Auto-refreshing @st.fragment!)
    # =========================================================================
    with tab_live:
        if live_poll:
            @st.fragment(run_every=1.5)
            def _live_panel():
                _render_live_monitor(hub, stat_card)

            _live_panel()
        else:
            if st.button("Refresh Now"):
                st.rerun()
            _render_live_monitor(hub, stat_card)

    # =========================================================================
    # TAB 2: PARALLEL LAUNCHER & MULTI-STAGE DAG BUILDER
    # =========================================================================
    with tab_launch:
        showcase_ops = is_showcase_mode()
        st.subheader("1. 1-Click Adaptive Parallel DAG Pipeline (Real Multi-Stage Execution)")
        st.caption(
            "Launches **Stage 1 in parallel** (System Audit + Turing O(n²) vs O(n) Benchmark + Automata Regex→MinDFA), "
            "then **Stage 2** (OLAP ETL Sync) automatically fires once Stage 1 completes, followed by **Stage 3** (Experiments PDF Report)!"
        )
        if st.button("Launch 3-Stage Parallel DAG Pipeline", type="primary", use_container_width=True):
            audit_label = "System Hardware & Runtime Audit" if showcase_ops else "System Hardware & Ollama Audit"
            t1 = hub.submit_task(audit_label, "system_audit", priority="HIGH")
            t2 = hub.submit_task("Turing 1-Tape vs 2-Tape Benchmark", "turing_benchmark", {"max_half_len": 6}, priority="HIGH")
            t3 = hub.submit_task("Automata Regex→MinDFA Compile", "automata_compile", {"regex": "(a|b)*abb", "test_str": "aabb"}, priority="NORMAL")
            t4 = hub.submit_task("OLAP Star Schema ETL Sync", "olap_etl", priority="HIGH", depends_on=[t1.task_id, t2.task_id, t3.task_id])
            t5 = hub.submit_task("Experiments PDF Report Build", "pdf_report", priority="NORMAL", depends_on=[t4.task_id])
            st.success(f"Dispatched 5-task DAG: Stage 1 (`{t1.task_id}`, `{t2.task_id}`, `{t3.task_id}`) → Stage 2 (`{t4.task_id}`) → Stage 3 (`{t5.task_id}`)! Switch to **Live Mission Control** to watch them run!")

        if not showcase_ops:
            st.divider()
            st.subheader("2. Parallel Multi-Model LLM Fan-Out (Auto-Discovered Local Ollama Models)")
            installed_models = discover_local_ollama_models()
            if not installed_models:
                st.info("No local Ollama models detected on `http://localhost:11434` right now. Start Ollama to enable Parallel Multi-Model Fan-Out.")
            else:
                fan_models = st.multiselect(
                    "Select Local Ollama Models to Run Simultaneously",
                    installed_models,
                    default=installed_models[: min(2, len(installed_models))],
                )
                fan_prompt = st.text_area(
                    "Prompt to Broadcast in Parallel",
                    placeholder="e.g. Compare deterministic vs nondeterministic Turing machines in 4 concise bullet points.",
                    height=80,
                    key="ops_fan_prompt",
                )
                if st.button("Fire Parallel Multi-Model Fan-Out", use_container_width=True, disabled=(not fan_models or not fan_prompt.strip())):
                    ids = []
                    for m in fan_models:
                        t = hub.submit_task(
                            name=f"LLM [{m}]",
                            task_type="ollama_infer",
                            params={"model": m, "prompt": fan_prompt.strip()},
                            priority="HIGH",
                            max_retries=1,
                        )
                        ids.append(t.task_id)
                    st.success(f"Launched {len(ids)} parallel Ollama workers: {', '.join(ids)}")

        st.divider()
        sec_num = "2" if showcase_ops else "3"
        st.subheader(f"{sec_num}. Dispatch Custom Real Lab Task (with Priority & DAG Dependency)")
        c1, c2, c3, c4 = st.columns([1.4, 1.2, 0.9, 1.3])
        exec_choices = ["olap_etl", "turing_benchmark", "automata_compile", "video_render", "pdf_report", "system_audit"]
        if not showcase_ops:
            exec_choices.append("shell_task")
        job_type = c1.selectbox(
            "Task Executor",
            exec_choices,
            index=0,
        )
        job_name = c2.text_input("Task Label", value=f"Run {job_type}")
        job_prio = c3.selectbox("Priority", list(PRIORITY_ORDER.keys()), index=2)
        existing_ids = [t["task_id"] for t in hub.snapshot()[:15]]
        dep_ids = c4.multiselect("Wait For (depends_on)", existing_ids)

        params: Dict[str, Any] = {}
        if job_type == "turing_benchmark":
            params["max_half_len"] = st.slider("Max Palindrome Half-Length", 2, 9, 6)
        elif job_type == "automata_compile":
            ac1, ac2 = st.columns(2)
            params["regex"] = ac1.text_input("Regex", value="(0|1)*00")
            params["test_str"] = ac2.text_input("Test String", value="10100")
        elif job_type == "video_render":
            vc1, vc2 = st.columns(2)
            params["topic"] = vc1.text_input("Video Topic", value="Chandu AI Lab Parallel Operations")
            params["num_scenes"] = vc2.slider("Scenes", 2, 5, 3)
        elif job_type == "shell_task":
            params["command"] = st.text_input("Command", value="python -m unittest discover -s tests")

        if st.button("Dispatch Task to Worker Pool", use_container_width=True):
            t = hub.submit_task(
                name=job_name.strip() or job_type,
                task_type=job_type,
                params=params,
                priority=job_prio,
                depends_on=dep_ids,
                max_retries=1,
            )
            st.success(f"Submitted `{t.task_id}` ({t.status})!")

    # =========================================================================
    # TAB 3: PARALLEL WORKER GANTT TIMELINE & PERSISTENT SQLITE HISTORY
    # =========================================================================
    with tab_gantt:
        snaps = hub.snapshot()
        st.subheader("Parallel Worker Wall-Clock Gantt Timeline")
        st.caption("Visualizes real concurrent worker thread overlap across wall-clock execution time.")
        _render_gantt_svg(snaps)

        st.divider()
        st.subheader("Persistent SQLite Execution History")
        if snaps:
            df = pd.DataFrame([
                {
                    "Task ID": t["task_id"],
                    "Name": t["name"],
                    "Type": t["task_type"],
                    "Priority": t["priority"],
                    "Status": t["status"],
                    "Worker": t["worker"],
                    "Duration (s)": t["duration_sec"],
                    "Dependencies": ", ".join(t["depends_on"]),
                }
                for t in snaps
            ])
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.download_button(
                "Export Operations History (CSV)",
                data=df.to_csv(index=False).encode("utf-8"),
                file_name="chandu_ops_hub_history.csv",
                mime="text/csv",
            )

"""
CK LABS — GPU + Multi-Core CPU Heavy Computation & Hardware Telemetry Engine
===========================================================================
Direct hardware execution engine powering the Desktop AI Lab App:
  - Live NVIDIA GPU telemetry via nvidia-smi (utilization, VRAM, temperature, watts)
  - 24-core per-CPU utilization, RAM & Disk telemetry via psutil
  - Real heavy compute workloads:
      1. matrix_gemm           (Multi-threaded PyTorch / CUDA / NumPy GEMM GFLOPS)
      2. numba_nbody           (Numba JIT parallel 3D N-body gravitational simulation)
      3. multicore_montecarlo  (Parallel multi-core Monte Carlo path simulation)
      4. automata_turing_stress (Parallel batch Compiler/Automata + Turing benchmarks)
  - Persistent compute job history (data/warehouse/compute_jobs.json)
"""

from __future__ import annotations

import concurrent.futures
import datetime
import functools
import json
import os
import shutil
import subprocess
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import psutil

try:
    import torch

    HAS_TORCH = True
except Exception:
    torch = None
    HAS_TORCH = False

try:
    from numba import njit, prange

    HAS_NUMBA = True
except Exception:
    njit = None
    prange = range
    HAS_NUMBA = False


COMPUTE_JOBS_FILE = Path("data") / "warehouse" / "compute_jobs.json"
CUDA_UPGRADE_CMD = "pip install --upgrade torch torchvision --index-url https://download.pytorch.org/whl/cu128"


def _no_window_flags() -> int:
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0


@functools.lru_cache(maxsize=1)
def _detect_nvenc() -> bool:
    """Check once whether ffmpeg supports h264_nvenc hardware GPU encoding."""
    if not shutil.which("ffmpeg"):
        return False
    try:
        res = subprocess.run(
            ["ffmpeg", "-hide_banner", "-encoders"],
            capture_output=True,
            text=True,
            timeout=3,
            creationflags=_no_window_flags(),
        )
        return "h264_nvenc" in (res.stdout or "")
    except Exception:
        return False


def _query_nvidia_smi() -> Dict[str, Any]:
    """Query NVIDIA GPU telemetry safely without flashing a Windows console."""
    if not shutil.which("nvidia-smi"):
        return {"available": False, "name": "No NVIDIA GPU detected", "utilization_pct": 0.0, "vram_used_mb": 0, "vram_total_mb": 0, "temp_c": 0, "power_w": 0.0}
    try:
        res = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=1.5,
            creationflags=_no_window_flags(),
        )
        line = (res.stdout or "").strip().splitlines()[0]
        parts = [p.strip() for p in line.split(",")]
        return {
            "available": True,
            "name": parts[0],
            "utilization_pct": float(parts[1]),
            "vram_used_mb": int(float(parts[2])),
            "vram_total_mb": int(float(parts[3])),
            "temp_c": int(float(parts[4])),
            "power_w": round(float(parts[5]), 1) if len(parts) > 5 and parts[5] not in ("N/A", "[N/A]") else 0.0,
        }
    except Exception:
        return {"available": False, "name": "GPU unavailable", "utilization_pct": 0.0, "vram_used_mb": 0, "vram_total_mb": 0, "temp_c": 0, "power_w": 0.0}


def get_hardware_telemetry() -> Dict[str, Any]:
    """Return real-time GPU, per-core CPU, RAM, Disk, and accelerator runtime telemetry."""
    cpu_total = float(psutil.cpu_percent(interval=0.05))
    per_core = [float(x) for x in psutil.cpu_percent(interval=None, percpu=True)]
    vm = psutil.virtual_memory()
    disk = psutil.disk_usage(os.getcwd())
    gpu = _query_nvidia_smi()

    torch_ver = torch.__version__ if HAS_TORCH else "not installed"
    torch_cuda = bool(HAS_TORCH and torch.cuda.is_available())
    cuda_hint = ""
    if gpu.get("available") and not torch_cuda:
        cuda_hint = CUDA_UPGRADE_CMD

    return {
        "timestamp": datetime.datetime.now().strftime("%H:%M:%S"),
        "gpu": gpu,
        "cpu": {
            "cores": os.cpu_count() or len(per_core) or 4,
            "utilization_pct": round(cpu_total, 1),
            "per_core": per_core[:32],
        },
        "ram": {
            "used_gb": round(vm.used / (1024 ** 3), 2),
            "free_gb": round(vm.available / (1024 ** 3), 2),
            "total_gb": round(vm.total / (1024 ** 3), 2),
            "percent": round(vm.percent, 1),
        },
        "disk": {
            "used_gb": round(disk.used / (1024 ** 3), 1),
            "total_gb": round(disk.total / (1024 ** 3), 1),
            "percent": round(disk.percent, 1),
        },
        "runtimes": {
            "torch": torch_ver,
            "torch_cuda": torch_cuda,
            "numba_jit": HAS_NUMBA,
            "ffmpeg_nvenc": _detect_nvenc(),
            "ollama_cli": bool(shutil.which("ollama")),
            "cuda_upgrade_hint": cuda_hint,
        },
    }


# ═══════════════════════════════════════════════════════════════════════════
# Heavy Computation Kernels
# ═══════════════════════════════════════════════════════════════════════════

if HAS_NUMBA:

    @njit(parallel=True, fastmath=True)
    def _numba_nbody_kernel(pos: np.ndarray, vel: np.ndarray, steps: int, dt: float) -> float:
        n = pos.shape[0]
        softening = 0.25
        for _ in range(steps):
            acc = np.zeros_like(pos)
            for i in prange(n):
                ax = 0.0
                ay = 0.0
                az = 0.0
                xi, yi, zi = pos[i, 0], pos[i, 1], pos[i, 2]
                for j in range(n):
                    dx = pos[j, 0] - xi
                    dy = pos[j, 1] - yi
                    dz = pos[j, 2] - zi
                    dist_sq = dx * dx + dy * dy + dz * dz + softening
                    inv = 1.0 / (dist_sq * np.sqrt(dist_sq))
                    ax += dx * inv
                    ay += dy * inv
                    az += dz * inv
                acc[i, 0] = ax
                acc[i, 1] = ay
                acc[i, 2] = az
            for i in prange(n):
                vel[i, 0] += acc[i, 0] * dt
                vel[i, 1] += acc[i, 1] * dt
                vel[i, 2] += acc[i, 2] * dt
                pos[i, 0] += vel[i, 0] * dt
                pos[i, 1] += vel[i, 1] * dt
                pos[i, 2] += vel[i, 2] * dt
        return float(np.mean(np.sqrt(vel[:, 0] ** 2 + vel[:, 1] ** 2 + vel[:, 2] ** 2)))

else:
    _numba_nbody_kernel = None


def _run_matrix_gemm(params: Dict[str, Any]) -> Dict[str, Any]:
    size = max(128, min(4096, int(params.get("size", 1024))))
    iterations = max(1, min(40, int(params.get("iterations", 6))))
    workers = max(1, min(os.cpu_count() or 24, int(params.get("workers", os.cpu_count() or 8))))

    t0 = time.perf_counter()
    if HAS_TORCH:
        torch.set_num_threads(workers)
        device = "cuda" if torch.cuda.is_available() else "cpu"
        a = torch.randn((size, size), dtype=torch.float32, device=device)
        b = torch.randn((size, size), dtype=torch.float32, device=device)
        # Warmup
        _ = torch.matmul(a, b)
        if device == "cuda":
            torch.cuda.synchronize()
        t0 = time.perf_counter()
        checksum = 0.0
        for _ in range(iterations):
            c = torch.matmul(a, b)
            checksum = float(c[0, 0].item())
        if device == "cuda":
            torch.cuda.synchronize()
        elapsed = max(1e-4, time.perf_counter() - t0)
        backend = f"PyTorch ({device.upper()} · {workers} threads)"
    else:
        a = np.random.randn(size, size).astype(np.float32)
        b = np.random.randn(size, size).astype(np.float32)
        checksum = 0.0
        for _ in range(iterations):
            c = a @ b
            checksum = float(c[0, 0])
        elapsed = max(1e-4, time.perf_counter() - t0)
        backend = "NumPy BLAS"

    flops = (2.0 * (size ** 3)) * iterations
    gflops = round((flops / 1e9) / elapsed, 2)
    return {
        "backend": backend,
        "matrix_shape": f"{size}x{size}",
        "iterations": iterations,
        "elapsed_sec": round(elapsed, 3),
        "gflops": gflops,
        "throughput_label": f"{gflops} GFLOPS",
        "checksum": round(checksum, 4),
    }


def _run_numba_nbody(params: Dict[str, Any]) -> Dict[str, Any]:
    n_particles = max(64, min(3000, int(params.get("particles", 600))))
    steps = max(2, min(60, int(params.get("steps", 10))))
    rng = np.random.default_rng(42)
    pos = rng.normal(0.0, 8.0, size=(n_particles, 3)).astype(np.float64)
    vel = rng.normal(0.0, 0.2, size=(n_particles, 3)).astype(np.float64)

    t0 = time.perf_counter()
    if _numba_nbody_kernel is not None:
        mean_speed = _numba_nbody_kernel(pos, vel, steps, 0.015)
        backend = f"Numba JIT Parallel ({os.cpu_count() or 8} cores)"
    else:
        for _ in range(steps):
            diff = pos[None, :, :] - pos[:, None, :]
            dist_sq = np.sum(diff ** 2, axis=-1) + 0.25
            inv = (dist_sq * np.sqrt(dist_sq)) ** -1
            acc = np.sum(diff * inv[:, :, None], axis=1)
            vel += acc * 0.015
            pos += vel * 0.015
        mean_speed = float(np.mean(np.linalg.norm(vel, axis=1)))
        backend = "NumPy Vectorized"
    elapsed = max(1e-4, time.perf_counter() - t0)
    interactions = (n_particles * n_particles) * steps
    m_inter_sec = round((interactions / 1e6) / elapsed, 2)
    return {
        "backend": backend,
        "particles": n_particles,
        "steps": steps,
        "elapsed_sec": round(elapsed, 3),
        "mean_speed": round(mean_speed, 4),
        "throughput_label": f"{m_inter_sec}M pair-ops/s",
    }


def _mc_chunk(seed: int, n: int) -> int:
    rng = np.random.default_rng(seed)
    x = rng.random(n)
    y = rng.random(n)
    return int(np.sum(x * x + y * y <= 1.0))


def _run_multicore_montecarlo(params: Dict[str, Any]) -> Dict[str, Any]:
    samples = max(50_000, min(50_000_000, int(params.get("samples", 6_000_000))))
    workers = max(1, min(os.cpu_count() or 24, int(params.get("workers", min(12, os.cpu_count() or 4)))))
    chunk_size = max(1000, samples // workers)

    t0 = time.perf_counter()
    hits = 0
    total_done = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(_mc_chunk, 100 + i, chunk_size) for i in range(workers)]
        for f in futs:
            hits += f.result()
            total_done += chunk_size
    elapsed = max(1e-4, time.perf_counter() - t0)
    pi_est = round(4.0 * hits / max(1, total_done), 6)
    sps = int(total_done / elapsed)
    return {
        "backend": f"ThreadPool ({workers} CPU workers)",
        "samples": total_done,
        "pi_estimate": pi_est,
        "elapsed_sec": round(elapsed, 3),
        "samples_per_sec": sps,
        "throughput_label": f"{round(sps / 1e6, 2)}M samples/s",
    }


def _run_automata_turing_stress(params: Dict[str, Any]) -> Dict[str, Any]:
    from core.automata_engine import minimize_dfa, nfa_to_dfa, regex_to_nfa, simulate_dfa
    from core.turing_engine import run_deterministic
    from core.turing_presets import build_presets

    rounds = max(1, min(40, int(params.get("rounds", 12))))
    workers = max(1, min(os.cpu_count() or 24, int(params.get("workers", 8))))
    presets = build_presets()
    pal1 = presets["DTM: Palindrome Checker (1-Tape)"]
    pal2 = presets["2-Tape TM: Palindrome Checker (O(n))"]

    def _unit_task(idx: int) -> int:
        nfa = regex_to_nfa("(a|b)*abb")
        mdfa = minimize_dfa(nfa_to_dfa(nfa))
        ok = simulate_dfa(mdfa, "aabbaabb")["accepted"]
        w = "ababa" * 2
        r1 = run_deterministic(pal1, w, max_steps=600)
        r2 = run_deterministic(pal2, w, max_steps=600)
        return 1 if (not ok and r1["status"] == "ACCEPT" and r2["status"] == "ACCEPT") else 0

    t0 = time.perf_counter()
    passed = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        for res in pool.map(_unit_task, range(rounds)):
            passed += res
    elapsed = max(1e-4, time.perf_counter() - t0)
    return {
        "backend": f"Parallel Formal CS ({workers} workers)",
        "batches_passed": f"{passed}/{rounds}",
        "elapsed_sec": round(elapsed, 3),
        "throughput_label": f"{round(rounds / elapsed, 1)} suites/s",
    }


# ═══════════════════════════════════════════════════════════════════════════
# Compute Manager
# ═══════════════════════════════════════════════════════════════════════════

WORKLOAD_RUNNERS = {
    "matrix_gemm": _run_matrix_gemm,
    "numba_nbody": _run_numba_nbody,
    "multicore_montecarlo": _run_multicore_montecarlo,
    "automata_turing_stress": _run_automata_turing_stress,
}


class ComputeManager:
    """Manages local CPU/GPU heavy compute jobs asynchronously with disk persistence."""

    def __init__(self, jobs_path: Path = COMPUTE_JOBS_FILE):
        self.jobs_path = Path(jobs_path)
        self._lock = threading.Lock()
        self._pool = concurrent.futures.ThreadPoolExecutor(max_workers=4, thread_name_prefix="ck-compute")
        self.jobs: Dict[str, Dict[str, Any]] = {}
        self._load_history()

    def _load_history(self) -> None:
        if not self.jobs_path.exists():
            return
        try:
            items = json.loads(self.jobs_path.read_text(encoding="utf-8"))
            if isinstance(items, list):
                for j in items[-50:]:
                    if isinstance(j, dict) and j.get("job_id"):
                        self.jobs[j["job_id"]] = j
        except Exception:
            pass

    def _save_history(self) -> None:
        try:
            self.jobs_path.parent.mkdir(parents=True, exist_ok=True)
            ordered = sorted(self.jobs.values(), key=lambda x: x.get("created_at", ""))[-50:]
            self.jobs_path.write_text(json.dumps(ordered, indent=2), encoding="utf-8")
        except Exception:
            pass

    def get_capabilities(self) -> Dict[str, Any]:
        return {
            "telemetry": get_hardware_telemetry(),
            "workloads": [
                {"id": "matrix_gemm", "title": "PyTorch / BLAS Tensor GEMM", "desc": "High-throughput float32 matrix multiplication measuring live GFLOPS across CPU threads or CUDA."},
                {"id": "numba_nbody", "title": "Numba Parallel 3D N-Body Physics", "desc": "JIT-compiled multi-core 3D gravitational N-body particle solver."},
                {"id": "multicore_montecarlo", "title": "Multi-Core Monte Carlo Pi Estimator", "desc": "Distributes millions of stochastic trajectories across up to 24 worker threads."},
                {"id": "automata_turing_stress", "title": "Parallel Formal CS Benchmark", "desc": "Runs batch DFA minimization + 1-Tape vs 2-Tape Turing Machine validation concurrently."},
            ],
        }

    def run_job_sync(self, workload_type: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute a heavy compute job synchronously and record it in history."""
        if workload_type not in WORKLOAD_RUNNERS:
            raise ValueError(f"Unknown workload: {workload_type}")
        jid = f"cmp_{uuid.uuid4().hex[:8]}"
        job = {
            "job_id": jid,
            "workload": workload_type,
            "params": dict(params or {}),
            "status": "RUNNING",
            "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "result": None,
            "error": "",
        }
        with self._lock:
            self.jobs[jid] = job
        try:
            res = WORKLOAD_RUNNERS[workload_type](job["params"])
            job["status"] = "DONE"
            job["result"] = res
        except Exception as exc:
            job["status"] = "FAILED"
            job["error"] = str(exc)
        with self._lock:
            self.jobs[jid] = job
            self._save_history()
        return job

    def submit_job(self, workload_type: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Launch a heavy compute job asynchronously in the background worker pool."""
        if workload_type not in WORKLOAD_RUNNERS:
            raise ValueError(f"Unknown workload: {workload_type}")
        jid = f"cmp_{uuid.uuid4().hex[:8]}"
        job = {
            "job_id": jid,
            "workload": workload_type,
            "params": dict(params or {}),
            "status": "RUNNING",
            "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "result": None,
            "error": "",
        }
        with self._lock:
            self.jobs[jid] = job
            self._save_history()

        def _worker() -> None:
            try:
                res = WORKLOAD_RUNNERS[workload_type](job["params"])
                job["status"] = "DONE"
                job["result"] = res
            except Exception as exc:
                job["status"] = "FAILED"
                job["error"] = str(exc)
            with self._lock:
                self.jobs[jid] = job
                self._save_history()

        self._pool.submit(_worker)
        return dict(job)

    def list_jobs(self) -> List[Dict[str, Any]]:
        with self._lock:
            return sorted(self.jobs.values(), key=lambda x: x.get("created_at", ""), reverse=True)[:50]


compute_manager = ComputeManager()

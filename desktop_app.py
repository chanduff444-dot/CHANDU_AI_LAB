"""
CK LABS — Native Desktop AI Lab Application Entrypoint
======================================================
Launches CK Labs as a dedicated Desktop Application (GPU + Multi-Core CPU):
  - Backend:  FastAPI + Uvicorn (desktop.server:app) on 127.0.0.1:8765
  - Default:  Opens native standalone desktop window (pywebview / Edge-App / Chrome-App / CustomTkinter)
  - --tk:     Opens CustomTkinter Native Control Center window with live RTX GPU & CPU telemetry
  - --server-only: Runs FastAPI Desktop Engine backend headlessly
"""

from __future__ import annotations

import argparse
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser

import uvicorn

from core.compute_engine import get_hardware_telemetry


def _wait_for_port(host: str, port: int, timeout: float = 10.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection((host, port), timeout=0.35):
                return True
        except OSError:
            time.sleep(0.15)
    return False


def _launch_app_window(url: str) -> None:
    """Open native standalone window via pywebview, Edge/Chrome --app mode, or fallback browser."""
    try:
        import webview  # type: ignore

        webview.create_window("CK Labs — Desktop AI & 3D Game Studio", url, width=1440, height=900)
        webview.start()
        return
    except Exception:
        pass

    edge_candidates = [
        shutil.which("msedge"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        shutil.which("chrome"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    for exe in edge_candidates:
        if exe and os.path.exists(exe):
            proc = subprocess.Popen([exe, f"--app={url}", "--window-size=1440,900"])
            proc.wait()
            return

    webbrowser.open(url)
    try:
        while True:
            time.sleep(1.0)
    except KeyboardInterrupt:
        pass


def _launch_tk_control_center(url: str) -> None:
    """Launch native CustomTkinter control center showing live RTX GPU & 24-core CPU meters."""
    import customtkinter as ctk

    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")

    root = ctk.CTk()
    root.title("CK Labs — Native GPU & Processor Desktop OS")
    root.geometry("540x360")
    root.configure(fg_color="#f8f9fb")

    hdr = ctk.CTkLabel(
        root,
        text="CK Labs Desktop AI OS",
        font=("Segoe UI", 22, "bold"),
        text_color="#0f172a",
    )
    hdr.pack(pady=(22, 4))

    sub = ctk.CTkLabel(
        root,
        text=f"Local Engine Backend Active at {url}",
        font=("Consolas", 12),
        text_color="#2563eb",
    )
    sub.pack(pady=(0, 14))

    gpu_lbl = ctk.CTkLabel(root, text="GPU: Detecting...", font=("Consolas", 13), text_color="#0b1528")
    gpu_lbl.pack(pady=4)
    cpu_lbl = ctk.CTkLabel(root, text="CPU: Detecting...", font=("Consolas", 13), text_color="#0b1528")
    cpu_lbl.pack(pady=4)
    ram_lbl = ctk.CTkLabel(root, text="RAM: Detecting...", font=("Consolas", 13), text_color="#475569")
    ram_lbl.pack(pady=4)

    def _refresh() -> None:
        tel = get_hardware_telemetry()
        g = tel["gpu"]
        gpu_lbl.configure(
            text=f"GPU: {g['name']} | {g['utilization_pct']}% | {g['vram_used_mb']}/{g['vram_total_mb']} MB | {g['temp_c']}°C"
            if g["available"]
            else "GPU: CPU Mode"
        )
        cpu_lbl.configure(text=f"CPU: {tel['cpu']['cores']} Cores | {tel['cpu']['utilization_pct']}% load")
        ram_lbl.configure(text=f"RAM: {tel['ram']['used_gb']} / {tel['ram']['total_gb']} GB ({tel['ram']['percent']}%)")
        root.after(2000, _refresh)

    btn_row = ctk.CTkFrame(root, fg_color="transparent")
    btn_row.pack(pady=24)

    ctk.CTkButton(
        btn_row,
        text="Open Desktop AI Studio",
        fg_color="#0b1528",
        hover_color="#2563eb",
        width=210,
        height=40,
        command=lambda: threading.Thread(target=_launch_app_window, args=(url,), daemon=True).start(),
    ).pack(side="left", padx=8)

    ctk.CTkButton(
        btn_row,
        text="Exit App",
        fg_color="#fb8c6c",
        hover_color="#ea580c",
        width=110,
        height=40,
        command=root.destroy,
    ).pack(side="left", padx=8)

    _refresh()
    root.mainloop()


def main() -> None:
    parser = argparse.ArgumentParser(description="CK Labs Desktop AI & 3D Game Studio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--server-only", action="store_true", help="Run desktop FastAPI backend headlessly")
    parser.add_argument("--tk", action="store_true", help="Open CustomTkinter Desktop Control Center")
    args = parser.parse_args()

    url = f"http://{args.host}:{args.port}"
    if args.server_only:
        uvicorn.run("desktop.server:app", host=args.host, port=args.port, log_level="warning")
        return

    srv_thread = threading.Thread(
        target=uvicorn.run,
        args=("desktop.server:app",),
        kwargs={"host": args.host, "port": args.port, "log_level": "warning"},
        daemon=True,
    )
    srv_thread.start()
    _wait_for_port(args.host, args.port, timeout=12.0)

    if args.tk:
        _launch_tk_control_center(url)
    else:
        _launch_app_window(url)


if __name__ == "__main__":
    main()

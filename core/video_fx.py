"""
Chandu AI Lab — Video Studio Phase 3 & 4 Engine
===============================================
  - Phase 3: Procedural Motion Clips (Animated Code Typing, Growing Bar Chart),
             Local AI B-Roll (Automatic1111 API), Logo Watermark & Lower-Third Overlays
  - Phase 4: Save/Reload Projects (.ckvid.json), NVIDIA NVENC Auto-Detect & High-Quality GIF Export
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import requests
from PIL import Image, ImageDraw

from core.video_engine import (
    VIDEO_OUTPUT_DIR,
    _encode_frames_ffmpeg,
    _load_font,
    _make_gradient_bg,
    _safe_slug,
    check_ffmpeg,
    ensure_video_dir,
)
from core.video_project import MEDIA_CACHE_DIR, ensure_media_cache

PROJECTS_DIR = Path("tool_outputs") / "video_projects"


def ensure_projects_dir() -> Path:
    PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
    return PROJECTS_DIR


# ---------------------------------------------------------------------------
# Phase 4: Hardware Encoder Detection & GIF Export
# ---------------------------------------------------------------------------
def detect_best_video_encoder() -> str:
    """Detect if NVIDIA h264_nvenc is usable, else fall back to libx264."""
    if not check_ffmpeg():
        return "libx264"
    try:
        res = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=8)
        if "h264_nvenc" in res.stdout:
            # Verify GPU is actually accessible with a 1-frame null test
            test = subprocess.run(
                [
                    "ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=black:s=128x128:d=0.1",
                    "-c:v", "h264_nvenc", "-f", "null", "-",
                ],
                capture_output=True,
                timeout=8,
            )
            if test.returncode == 0:
                return "h264_nvenc"
    except Exception:
        pass
    return "libx264"


def export_mp4_to_gif(mp4_path: str, fps: int = 12, width: int = 640) -> Path:
    """Convert an MP4 into a crisp palette-optimized animated GIF via FFmpeg."""
    if not check_ffmpeg():
        raise RuntimeError("FFmpeg not found in PATH.")
    src = Path(mp4_path)
    gif_path = src.with_suffix(".gif")
    vf = f"fps={fps},scale={width}:-1:flags=lanczos,split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse"
    cmd = ["ffmpeg", "-y", "-i", str(src), "-vf", vf, "-loop", "0", str(gif_path)]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if res.returncode != 0 or not gif_path.exists():
        raise RuntimeError(f"GIF export failed: {(res.stderr or res.stdout)[-300:]}")
    return gif_path


# ---------------------------------------------------------------------------
# Phase 4: Save & Reload Video Projects (.ckvid.json)
# ---------------------------------------------------------------------------
def save_video_project(project_name: str, project_data: Dict[str, Any]) -> Path:
    ensure_projects_dir()
    slug = _safe_slug(project_name)
    out = PROJECTS_DIR / f"{slug}.ckvid.json"
    payload = dict(project_data)
    payload["name"] = project_name
    payload["saved_at"] = datetime.now().isoformat(timespec="seconds")
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out


def list_video_projects() -> List[Dict[str, Any]]:
    ensure_projects_dir()
    items: List[Dict[str, Any]] = []
    for p in sorted(PROJECTS_DIR.glob("*.ckvid.json"), key=lambda x: x.stat().st_mtime, reverse=True):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            items.append({
                "path": str(p),
                "name": data.get("name", p.stem),
                "clips": len(data.get("timeline", [])),
                "saved_at": data.get("saved_at", ""),
            })
        except Exception:
            continue
    return items


def load_video_project(path: str) -> Dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Phase 3: Procedural Motion Scenes (Animated Code Typing & Growing Bar Chart)
# ---------------------------------------------------------------------------
def render_code_typing_mp4(
    code_text: str,
    window_title: str = "chandu_ai_lab.py",
    resolution: Tuple[int, int] = (1280, 720),
    fps: int = 24,
    duration_sec: float = 4.0,
) -> Path:
    """Render an animated dark IDE window typing code character-by-character."""
    ensure_video_dir()
    w, h = resolution
    base_bg = _make_gradient_bg(w, h, (10, 14, 24), (20, 24, 38))
    scale = h / 720.0
    font_title = _load_font(max(14, int(18 * scale)), bold=True)
    font_code = _load_font(max(15, int(22 * scale)), bold=False)

    clean_code = (code_text or "print('Hello Chandu AI Lab')").replace("\t", "    ")
    total_chars = max(1, len(clean_code))
    total_frames = max(12, int(round(fps * duration_sec)))
    out_path = VIDEO_OUTPUT_DIR / f"code-{uuid.uuid4().hex[:8]}.mp4"

    win_x, win_y = int(w * 0.08), int(h * 0.10)
    win_w, win_h = int(w * 0.84), int(h * 0.80)
    bar_h = int(44 * scale)

    def _gen():
        for fi in range(total_frames):
            t = fi / float(max(1, total_frames - 1))
            typed_n = int(min(total_chars, round(total_chars * min(1.0, t / 0.85))))
            visible = clean_code[:typed_n]
            cursor_on = (fi // max(1, fps // 3)) % 2 == 0

            img = Image.fromarray(base_bg.copy(), mode="RGB")
            draw = ImageDraw.Draw(img)

            # IDE Window frame
            draw.rounded_rectangle(
                (win_x, win_y, win_x + win_w, win_y + win_h),
                radius=16,
                fill=(17, 22, 34),
                outline=(243, 198, 63),
                width=2,
            )
            # Top title bar
            draw.rounded_rectangle(
                (win_x, win_y, win_x + win_w, win_y + bar_h),
                radius=16,
                fill=(26, 33, 50),
            )
            # macOS-style window dots
            dot_y = win_y + bar_h // 2
            for di, col in enumerate([(239, 68, 68), (245, 158, 11), (34, 197, 94)]):
                dx = win_x + int(22 * scale) + di * int(22 * scale)
                draw.ellipse((dx - 6, dot_y - 6, dx + 6, dot_y + 6), fill=col)

            draw.text((win_x + int(95 * scale), win_y + int(11 * scale)), window_title, font=font_title, fill=(203, 213, 225))

            # Render lines with line numbers + subtle syntax coloring
            lines = visible.splitlines() or [""]
            line_h = int(31 * scale)
            code_y = win_y + bar_h + int(20 * scale)
            max_lines = max(1, (win_h - bar_h - int(40 * scale)) // line_h)
            start_line = max(0, len(lines) - max_lines)

            for li, ln in enumerate(lines[start_line:], start=start_line + 1):
                y_pos = code_y + (li - start_line - 1) * line_h
                draw.text((win_x + int(18 * scale), y_pos), f"{li:2d}", font=font_code, fill=(100, 116, 139))
                color = (226, 232, 240)
                stripped = ln.strip()
                if stripped.startswith("#"):
                    color = (100, 116, 139)
                elif any(stripped.startswith(kw) for kw in ("def ", "class ", "import ", "from ", "return ")):
                    color = (243, 198, 63)
                elif "=" in stripped:
                    color = (125, 211, 252)
                display_ln = ln + ("|" if (li == len(lines) and cursor_on) else "")
                draw.text((win_x + int(62 * scale), y_pos), display_ln[:78], font=font_code, fill=color)

            yield np.asarray(img, dtype=np.uint8)

    _encode_frames_ffmpeg(out_path, w, h, fps, _gen())
    return out_path


def render_metric_chart_mp4(
    chart_title: str,
    metrics_spec: str,
    resolution: Tuple[int, int] = (1280, 720),
    fps: int = 24,
    duration_sec: float = 3.5,
) -> Path:
    """
    Render an animated growing bar chart from `Label:Value` lines or comma-separated pairs.
    Example: `Brain:117, OLAP:48, GameLab:35, Video:28`
    """
    ensure_video_dir()
    pairs: List[Tuple[str, float]] = []
    for token in re.split(r"[,\n]+", metrics_spec or ""):
        if ":" in token:
            k, v = token.split(":", 1)
            try:
                pairs.append((k.strip()[:16], float(v.strip())))
            except ValueError:
                continue
    if not pairs:
        pairs = [("Brain", 117.0), ("OLAP 3D", 64.0), ("Game Lab", 42.0), ("Video", 31.0)]
    pairs = pairs[:6]
    max_val = max(v for _, v in pairs) or 1.0

    w, h = resolution
    base_bg = _make_gradient_bg(w, h, (11, 16, 28), (26, 20, 14))
    scale = h / 720.0
    font_title = _load_font(max(24, int(40 * scale)), bold=True)
    font_lbl = _load_font(max(15, int(22 * scale)), bold=True)
    font_val = _load_font(max(15, int(20 * scale)), bold=True)

    palette = [
        (243, 198, 63),
        (56, 189, 248),
        (74, 222, 128),
        (242, 106, 33),
        (167, 139, 250),
        (244, 114, 182),
    ]

    total_frames = max(12, int(round(fps * duration_sec)))
    out_path = VIDEO_OUTPUT_DIR / f"chart-{uuid.uuid4().hex[:8]}.mp4"

    def _gen():
        for fi in range(total_frames):
            t = fi / float(max(1, total_frames - 1))
            ease = 1.0 - (1.0 - min(1.0, t / 0.70)) ** 3

            img = Image.fromarray(base_bg.copy(), mode="RGB")
            draw = ImageDraw.Draw(img)

            pad_x = int(w * 0.08)
            draw.text((pad_x, int(h * 0.09)), chart_title[:44], font=font_title, fill=(248, 250, 252))
            draw.rounded_rectangle((pad_x, int(h * 0.19), pad_x + int(w * 0.16), int(h * 0.19) + 5), radius=2, fill=(243, 198, 63))

            base_y = int(h * 0.80)
            max_bar_h = int(h * 0.48)
            area_w = w - 2 * pad_x
            slot_w = area_w // len(pairs)
            bar_w = int(slot_w * 0.56)

            # Baseline
            draw.line([(pad_x, base_y), (w - pad_x, base_y)], fill=(71, 85, 105), width=2)

            for idx, (lbl, val) in enumerate(pairs):
                cur_val = val * ease
                bh = max(4, int((cur_val / max_val) * max_bar_h))
                bx = pad_x + idx * slot_w + (slot_w - bar_w) // 2
                col = palette[idx % len(palette)]
                draw.rounded_rectangle((bx, base_y - bh, bx + bar_w, base_y), radius=10, fill=col)

                val_str = f"{cur_val:.0f}" if val >= 10 else f"{cur_val:.1f}"
                vb = draw.textbbox((0, 0), val_str, font=font_val)
                draw.text((bx + (bar_w - (vb[2] - vb[0])) // 2, base_y - bh - int(32 * scale)), val_str, font=font_val, fill=(248, 250, 252))

                lb = draw.textbbox((0, 0), lbl, font=font_lbl)
                draw.text((bx + (bar_w - (lb[2] - lb[0])) // 2, base_y + int(14 * scale)), lbl, font=font_lbl, fill=(203, 213, 225))

            yield np.asarray(img, dtype=np.uint8)

    _encode_frames_ffmpeg(out_path, w, h, fps, _gen())
    return out_path


# ---------------------------------------------------------------------------
# Phase 3: Local AI B-Roll (Automatic1111 WebUI API)
# ---------------------------------------------------------------------------
def generate_ai_broll_image(
    prompt: str,
    sd_url: str = "http://127.0.0.1:7860",
    width: int = 768,
    height: int = 448,
) -> str:
    """Generate an AI B-roll image from local Automatic1111 API and save to media cache."""
    ensure_media_cache()
    endpoint = f"{sd_url.rstrip('/')}/sdapi/v1/txt2img"
    resp = requests.post(
        endpoint,
        json={"prompt": prompt, "steps": 20, "width": width, "height": height},
        timeout=90,
    )
    resp.raise_for_status()
    images = resp.json().get("images") or []
    if not images:
        raise RuntimeError("Automatic1111 returned no images.")
    raw = base64.b64decode(images[0])
    out_path = MEDIA_CACHE_DIR / f"broll-{uuid.uuid4().hex[:8]}.png"
    out_path.write_bytes(raw)
    return str(out_path)


# ---------------------------------------------------------------------------
# Phase 3: Logo Watermark & Lower-Third Overlays (FFmpeg)
# ---------------------------------------------------------------------------
def _make_lower_third_png(name: str, subtitle: str, width: int, height: int) -> Path:
    ensure_media_cache()
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    scale = height / 720.0
    font_name = _load_font(max(20, int(28 * scale)), bold=True)
    font_sub = _load_font(max(14, int(18 * scale)), bold=False)

    box_x = int(width * 0.05)
    box_y = int(height * 0.78)
    nb = draw.textbbox((0, 0), name, font=font_name)
    sb = draw.textbbox((0, 0), subtitle, font=font_sub)
    box_w = max(nb[2] - nb[0], sb[2] - sb[0]) + int(56 * scale)
    box_h = int(84 * scale)

    draw.rounded_rectangle(
        (box_x, box_y, box_x + box_w, box_y + box_h),
        radius=12,
        fill=(14, 20, 34, 215),
        outline=(243, 198, 63, 220),
        width=2,
    )
    # Gold vertical accent bar
    draw.rounded_rectangle((box_x + 10, box_y + 12, box_x + 16, box_y + box_h - 12), radius=3, fill=(243, 198, 63, 255))
    draw.text((box_x + 28, box_y + int(12 * scale)), name, font=font_name, fill=(248, 250, 252, 255))
    draw.text((box_x + 28, box_y + int(48 * scale)), subtitle, font=font_sub, fill=(203, 213, 225, 240))

    out = MEDIA_CACHE_DIR / f"lt-{uuid.uuid4().hex[:8]}.png"
    img.save(out, format="PNG")
    return out


def apply_overlays_ffmpeg(
    input_mp4: Path,
    output_mp4: Path,
    width: int,
    height: int,
    logo_path: Optional[str] = None,
    logo_corner: str = "Top-Right",
    logo_width: int = 120,
    logo_opacity: float = 0.85,
    lower_third_name: str = "",
    lower_third_sub: str = "",
    lower_third_duration: float = 5.0,
) -> Path:
    """Apply optional PNG Logo Watermark and/or Lower-Third card via FFmpeg overlay filter."""
    has_logo = bool(logo_path and os.path.exists(logo_path))
    has_lt = bool(lower_third_name.strip())

    if not has_logo and not has_lt:
        shutil.copy2(input_mp4, output_mp4)
        return output_mp4

    inputs = ["-i", str(input_mp4)]
    fc_parts: List[str] = []
    cur_v = "[0:v]"
    next_in = 1
    lt_png: Optional[Path] = None

    try:
        if has_logo:
            inputs.extend(["-i", str(logo_path)])
            pos_map = {
                "Top-Right": "W-w-24:24",
                "Top-Left": "24:24",
                "Bottom-Right": "W-w-24:H-h-24",
                "Bottom-Left": "24:H-h-24",
            }
            xy = pos_map.get(logo_corner, "W-w-24:24")
            fc_parts.append(f"[{next_in}:v]scale={int(logo_width)}:-1,format=rgba,colorchannelmixer=aa={logo_opacity:.2f}[logo]")
            fc_parts.append(f"{cur_v}[logo]overlay={xy}[v_logo]")
            cur_v = "[v_logo]"
            next_in += 1

        if has_lt:
            lt_png = _make_lower_third_png(lower_third_name.strip(), lower_third_sub.strip(), width, height)
            inputs.extend(["-i", str(lt_png)])
            enable_expr = f"between(t,0.3,{max(1.0, float(lower_third_duration)):.2f})"
            fc_parts.append(f"{cur_v}[{next_in}:v]overlay=0:0:enable='{enable_expr}'[v_lt]")
            cur_v = "[v_lt]"
            next_in += 1

        cmd = [
            "ffmpeg", "-y",
            *inputs,
            "-filter_complex", ";".join(fc_parts),
            "-map", cur_v,
            "-map", "0:a?",
            "-c:v", "libx264", "-preset", "fast", "-crf", "21", "-pix_fmt", "yuv420p",
            "-c:a", "copy",
            "-movflags", "+faststart",
            str(output_mp4),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"Overlay render failed: {(res.stderr or res.stdout)[-400:]}")
    finally:
        if lt_png and lt_png.exists():
            lt_png.unlink(missing_ok=True)

    return output_mp4


# ---------------------------------------------------------------------------
# Phase 5: Built-in Screen Recorder (Windows gdigrab), PiP / Split-Screen & ComfyUI
# ---------------------------------------------------------------------------
def record_screen_to_mp4(duration_sec: float = 5.0, fps: int = 15) -> str:
    """Record the live Windows desktop using FFmpeg gdigrab directly into MP4."""
    if not check_ffmpeg():
        raise RuntimeError("FFmpeg not found in PATH.")
    if os.name != "nt":
        raise RuntimeError("Built-in gdigrab screen recorder is supported on Windows.")

    ensure_media_cache()
    out_path = MEDIA_CACHE_DIR / f"screen-{datetime.now().strftime('%H%M%S')}-{uuid.uuid4().hex[:5]}.mp4"
    dur = max(2.0, min(60.0, float(duration_sec)))
    cmd = [
        "ffmpeg", "-y",
        "-f", "gdigrab",
        "-framerate", str(max(8, min(30, int(fps)))),
        "-t", f"{dur:.1f}",
        "-i", "desktop",
        "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
        "-movflags", "+faststart",
        str(out_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=int(dur) + 30)
    if res.returncode != 0 or not out_path.exists():
        raise RuntimeError(f"Screen recording failed: {(res.stderr or res.stdout)[-300:]}")
    return str(out_path)


def apply_pip_or_split_ffmpeg(
    main_mp4: Path,
    secondary_mp4: str,
    output_mp4: Path,
    width: int,
    height: int,
    layout: str = "Picture-in-Picture (Bottom-Right)",
    pip_scale: float = 0.28,
) -> Path:
    """
    Phase 5: Composite a secondary video clip over the main timeline as:
      - Picture-in-Picture (Bottom-Right / Top-Right / Bottom-Left / Top-Left)
      - Split-Screen (Left / Right)
    """
    if not secondary_mp4 or not os.path.exists(secondary_mp4):
        shutil.copy2(main_mp4, output_mp4)
        return output_mp4

    if layout == "Split-Screen (Left / Right)":
        half_w = (width // 2) - (width // 2) % 2
        fc = (
            f"[0:v]scale={half_w}:{height}:force_original_aspect_ratio=increase,crop={half_w}:{height}[left];"
            f"[1:v]scale={half_w}:{height}:force_original_aspect_ratio=increase,crop={half_w}:{height}[right];"
            f"[left][right]hstack=inputs=2[vout]"
        )
    else:
        pip_w = max(120, int(width * max(0.15, min(0.5, pip_scale))))
        pip_w -= pip_w % 2
        pos_map = {
            "Picture-in-Picture (Bottom-Right)": "W-w-28:H-h-28",
            "Picture-in-Picture (Top-Right)": "W-w-28:28",
            "Picture-in-Picture (Bottom-Left)": "28:H-h-28",
            "Picture-in-Picture (Top-Left)": "28:28",
        }
        xy = pos_map.get(layout, "W-w-28:H-h-28")
        fc = (
            f"[1:v]scale={pip_w}:-2,pad=iw+6:ih+6:3:3:color=0xf3c63f[pip];"
            f"[0:v][pip]overlay={xy}:shortest=1[vout]"
        )

    cmd = [
        "ffmpeg", "-y",
        "-i", str(main_mp4),
        "-stream_loop", "-1", "-i", str(secondary_mp4),
        "-filter_complex", fc,
        "-map", "[vout]",
        "-map", "0:a?",
        "-c:v", "libx264", "-preset", "fast", "-crf", "21", "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        "-shortest",
        "-movflags", "+faststart",
        str(output_mp4),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"PiP/Split-Screen render failed: {(res.stderr or res.stdout)[-400:]}")
    return output_mp4


def check_comfyui_status(comfy_url: str = "http://127.0.0.1:8188") -> Tuple[bool, str]:
    """Check if a local ComfyUI server (AnimateDiff / Wan2.1) is reachable."""
    try:
        resp = requests.get(f"{comfy_url.rstrip('/')}/system_stats", timeout=3)
        if resp.status_code == 200:
            return True, "ComfyUI Online"
        return False, f"HTTP {resp.status_code}"
    except Exception:
        return False, "ComfyUI Offline (start ComfyUI on :8188 to enable)"

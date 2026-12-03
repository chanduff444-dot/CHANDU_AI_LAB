"""
Chandu AI Lab — Local Video Generation Engine (PIL + NumPy + FFmpeg + Ollama)
=============================================================================
Generates real H.264 .mp4 videos 100% locally:
  1. Text-to-Video Storyboard: Uses local Ollama to write scene-by-scene scripts
     and renders kinetic typography + animated motion graphics into HD MP4.
  2. Image-to-Video (Ken Burns): Turns uploaded images into smooth pan/zoom
     MP4 videos with optional title captions and crossfades.
  3. Optional Audio Muxing: Attaches uploaded WAV/MP3 voiceover or music tracks
     directly via FFmpeg.
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont

VIDEO_OUTPUT_DIR = Path("tool_outputs") / "videos"
DEFAULT_OLLAMA_URL = "http://localhost:11434/api/chat"

THEMES: Dict[str, Dict[str, Any]] = {
    "Chandu Gold Dark": {
        "bg_top": (11, 15, 25),
        "bg_bot": (30, 24, 12),
        "accent": (243, 198, 63),
        "accent2": (59, 130, 246),
        "title": (248, 250, 252),
        "body": (203, 213, 225),
        "muted": (148, 163, 184),
    },
    "Cyber Neon": {
        "bg_top": (10, 8, 28),
        "bg_bot": (24, 10, 48),
        "accent": (56, 189, 248),
        "accent2": (192, 132, 252),
        "title": (248, 250, 252),
        "body": (224, 242, 254),
        "muted": (148, 163, 184),
    },
    "Cinema Minimal": {
        "bg_top": (15, 17, 21),
        "bg_bot": (28, 32, 40),
        "accent": (242, 106, 33),
        "accent2": (94, 184, 138),
        "title": (255, 255, 255),
        "body": (212, 212, 216),
        "muted": (161, 161, 170),
    },
    "Blueprint Tech": {
        "bg_top": (8, 22, 42),
        "bg_bot": (14, 42, 74),
        "accent": (52, 211, 153),
        "accent2": (96, 165, 250),
        "title": (240, 253, 250),
        "body": (186, 230, 253),
        "muted": (125, 211, 252),
    },
}


def ensure_video_dir() -> Path:
    VIDEO_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    return VIDEO_OUTPUT_DIR


def check_ffmpeg() -> bool:
    return bool(shutil.which("ffmpeg"))


def _safe_slug(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", (text or "video").strip().lower()).strip("-")
    return slug[:36] or "video"


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = []
    fonts_dir = Path("fonts")
    if fonts_dir.exists():
        for ext in ("*.ttf", "*.otf"):
            candidates.extend(str(p) for p in fonts_dir.glob(ext))

    if bold:
        candidates.extend([
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/calibrib.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ])
    else:
        candidates.extend([
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/calibri.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ])

    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> List[str]:
    words = str(text or "").split()
    if not words:
        return []
    lines: List[str] = []
    cur = words[0]
    for w in words[1:]:
        test = f"{cur} {w}"
        bbox = draw.textbbox((0, 0), test, font=font)
        if (bbox[2] - bbox[0]) <= max_width:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def _make_gradient_bg(width: int, height: int, top_rgb: Tuple[int, int, int], bot_rgb: Tuple[int, int, int]) -> np.ndarray:
    y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]
    x = np.linspace(0.0, 1.0, width, dtype=np.float32)[None, :]
    mix = np.clip(0.75 * y + 0.25 * x, 0.0, 1.0)[:, :, None]
    top = np.array(top_rgb, dtype=np.float32)[None, None, :]
    bot = np.array(bot_rgb, dtype=np.float32)[None, None, :]
    arr = (top * (1.0 - mix) + bot * mix).astype(np.uint8)
    return arr


# ---------------------------------------------------------------------------
# AI Storyboard Generator (Ollama + Offline Fallback)
# ---------------------------------------------------------------------------
def _fallback_storyboard(topic: str, num_scenes: int) -> List[Dict[str, str]]:
    templates = [
        ("Introduction", f"Exploring {topic}: core idea, why it matters, and real-world impact.", "INTRO"),
        ("How It Works", f"Breaking down the key architecture and step-by-step workflow of {topic}.", "MECHANISM"),
        ("Core Components", f"Understanding the essential building blocks that power {topic} in practice.", "ARCHITECTURE"),
        ("Real-World Use", f"Where {topic} shines in modern AI systems, analytics, and daily engineering.", "APPLICATIONS"),
        ("Key Takeaway", f"Mastering {topic} unlocks faster decisions, deeper insight, and scalable design.", "SUMMARY"),
        ("Next Steps", f"Experiment directly inside Chandu AI Lab to test and extend {topic} locally.", "ACTION"),
    ]
    scenes = []
    for i in range(max(2, min(num_scenes, len(templates)))):
        title, body, tag = templates[i]
        scenes.append({"tag": tag, "title": title if i > 0 else topic[:48], "body": body})
    return scenes


def generate_storyboard_ollama(
    topic: str,
    num_scenes: int = 4,
    model: str = "mistral:latest",
    ollama_url: str = DEFAULT_OLLAMA_URL,
) -> Tuple[List[Dict[str, str]], str]:
    """Generate a structured scene-by-scene storyboard JSON via local Ollama."""
    prompt = f"""Create a {num_scenes}-scene short explainer video storyboard about: "{topic}".
Return ONLY a valid JSON array of {num_scenes} objects. Each object MUST have:
- "tag": short 1-2 word uppercase label (e.g. "INTRO", "CORE IDEA", "EXAMPLE", "SUMMARY")
- "title": punchy scene headline (max 7 words)
- "body": clear visual narration text (1-2 concise sentences, max 28 words)

Do not wrap in markdown or add any text outside the JSON array."""

    try:
        resp = requests.post(
            ollama_url,
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
            },
            timeout=60,
        )
        resp.raise_for_status()
        content = resp.json().get("message", {}).get("content", "").strip()
        match = re.search(r"\[.*\]", content, re.S)
        if match:
            parsed = json.loads(match.group(0))
            cleaned = []
            for idx, item in enumerate(parsed[:num_scenes]):
                if not isinstance(item, dict):
                    continue
                cleaned.append({
                    "tag": str(item.get("tag", f"SCENE {idx + 1}"))[:18].upper(),
                    "title": str(item.get("title", f"Scene {idx + 1}"))[:64],
                    "body": str(item.get("body", ""))[:220],
                })
            if len(cleaned) >= 2:
                return cleaned, f"Ollama ({model})"
    except Exception:
        pass

    return _fallback_storyboard(topic, num_scenes), "Offline Template Fallback"


# ---------------------------------------------------------------------------
# Frame Renderers (Kinetic Motion Graphics + Ken Burns Image-to-Video)
# ---------------------------------------------------------------------------
def _render_motion_scene_frame(
    base_bg: np.ndarray,
    scene: Dict[str, str],
    scene_idx: int,
    total_scenes: int,
    local_t: float,
    global_progress: float,
    theme: Dict[str, Any],
    fonts: Dict[str, Any],
) -> np.ndarray:
    """Render one animated 24/30fps frame for a storyboard scene."""
    h, w, _ = base_bg.shape
    img = Image.fromarray(base_bg.copy(), mode="RGB")
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)

    # Animated floating glowing particles / orbs
    acc1 = theme["accent"]
    acc2 = theme["accent2"]
    for i in range(7):
        phase = local_t * 2.2 + i * 1.15 + scene_idx * 0.7
        cx = int(w * (0.12 + 0.13 * i) + math.sin(phase) * (w * 0.035))
        cy = int(h * (0.18 + ((i * 29) % 62) / 100.0) + math.cos(phase * 0.85) * (h * 0.04))
        rad = int(min(w, h) * (0.04 + (i % 3) * 0.025))
        col = (*acc1, 22) if i % 2 == 0 else (*acc2, 24)
        odraw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=col)

    # Subtle animated tech grid lines on bottom-right
    grid_alpha = 20
    step = max(40, w // 24)
    for gx in range(0, w, step):
        odraw.line([(gx, 0), (gx, h)], fill=(*acc2, grid_alpha), width=1)
    for gy in range(0, h, step):
        odraw.line([(0, gy), (w, gy)], fill=(*acc2, grid_alpha), width=1)

    # Smooth ease-out entrance + subtle fade-out at end of scene
    enter = min(1.0, local_t / 0.16)
    ease = 1.0 - (1.0 - enter) ** 3
    exit_fade = 1.0 if local_t < 0.88 else max(0.0, (1.0 - local_t) / 0.12)
    alpha_scale = max(0.05, min(1.0, ease * exit_fade))

    pad_x = int(w * 0.075)
    slide_y = int((1.0 - ease) * (h * 0.04))

    # Tag pill
    tag_text = str(scene.get("tag", f"SCENE {scene_idx + 1}")).upper()
    tag_bbox = odraw.textbbox((0, 0), tag_text, font=fonts["tag"])
    tw = tag_bbox[2] - tag_bbox[0]
    th = tag_bbox[3] - tag_bbox[1]
    tag_y = int(h * 0.14) + slide_y
    odraw.rounded_rectangle(
        (pad_x, tag_y, pad_x + tw + 34, tag_y + th + 18),
        radius=16,
        fill=(*acc1, int(46 * alpha_scale)),
        outline=(*acc1, int(180 * alpha_scale)),
        width=2,
    )
    odraw.text((pad_x + 17, tag_y + 8), tag_text, font=fonts["tag"], fill=(*acc1, int(255 * alpha_scale)))

    # Scene counter on top right
    counter = f"{scene_idx + 1:02d} / {total_scenes:02d}"
    cb = odraw.textbbox((0, 0), counter, font=fonts["tag"])
    odraw.text((w - pad_x - (cb[2] - cb[0]), tag_y + 8), counter, font=fonts["tag"], fill=(*theme["muted"], int(220 * alpha_scale)))

    # Main Title
    title_y = int(h * 0.25) + slide_y
    title_lines = _wrap_text(odraw, scene.get("title", ""), fonts["title"], int(w * 0.82))[:2]
    for ln in title_lines:
        odraw.text((pad_x, title_y), ln, font=fonts["title"], fill=(*theme["title"], int(255 * alpha_scale)))
        title_y += int(h * 0.095)

    # Animated Gold/Accent Bar
    bar_w = int(w * (0.12 + 0.18 * local_t))
    bar_y = title_y + int(h * 0.015)
    odraw.rounded_rectangle((pad_x, bar_y, pad_x + bar_w, bar_y + 6), radius=3, fill=(*acc1, int(245 * alpha_scale)))

    # Body text
    body_y = bar_y + int(h * 0.055)
    body_lines = _wrap_text(odraw, scene.get("body", ""), fonts["body"], int(w * 0.82))[:4]
    for ln in body_lines:
        odraw.text((pad_x, body_y), ln, font=fonts["body"], fill=(*theme["body"], int(240 * alpha_scale)))
        body_y += int(h * 0.068)

    # Animated waveform visualizer strip along lower-right
    wave_y = int(h * 0.80)
    for b in range(28):
        bx = w - pad_x - (28 - b) * 12
        bh = int((0.35 + 0.65 * abs(math.sin(local_t * 10.0 + b * 0.45))) * (h * 0.055))
        odraw.rounded_rectangle((bx, wave_y - bh, bx + 6, wave_y + bh // 3), radius=3, fill=(*acc1, 150))

    # Footer watermark + global progress bar
    odraw.text((pad_x, int(h * 0.86)), "CHANDU AI LAB  •  VIDEO STUDIO", font=fonts["footer"], fill=(*theme["muted"], 200))
    prog_y = int(h * 0.91)
    prog_w = w - 2 * pad_x
    odraw.rounded_rectangle((pad_x, prog_y, pad_x + prog_w, prog_y + 8), radius=4, fill=(255, 255, 255, 35))
    odraw.rounded_rectangle(
        (pad_x, prog_y, pad_x + max(8, int(prog_w * global_progress)), prog_y + 8),
        radius=4,
        fill=(*acc1, 240),
    )

    out = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    return np.asarray(out, dtype=np.uint8)


def _render_ken_burns_frame(
    pil_img: Image.Image,
    width: int,
    height: int,
    local_t: float,
    caption: str,
    global_progress: float,
    accent: Tuple[int, int, int],
    fonts: Dict[str, Any],
) -> np.ndarray:
    """Apply smooth Ken Burns zoom + pan to an image and overlay caption + progress bar."""
    src_w, src_h = pil_img.size
    target_ratio = width / float(height)
    src_ratio = src_w / float(src_h)

    if src_ratio > target_ratio:
        base_h = src_h
        base_w = int(src_h * target_ratio)
    else:
        base_w = src_w
        base_h = int(src_w / target_ratio)

    # Smooth zoom from 1.00x -> 1.14x
    zoom = 1.0 + 0.14 * local_t
    crop_w = max(2, int(base_w / zoom))
    crop_h = max(2, int(base_h / zoom))

    max_dx = max(0, src_w - crop_w)
    max_dy = max(0, src_h - crop_h)
    x0 = int(max_dx * (0.35 + 0.30 * local_t))
    y0 = int(max_dy * (0.50 - 0.15 * local_t))

    cropped = pil_img.crop((x0, y0, x0 + crop_w, y0 + crop_h)).resize((width, height), Image.Resampling.LANCZOS)
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)

    # Subtle bottom gradient vignette for caption readability
    if caption.strip():
        bar_top = int(height * 0.76)
        odraw.rectangle((0, bar_top, width, height), fill=(8, 12, 20, 175))
        lines = _wrap_text(odraw, caption.strip(), fonts["body"], int(width * 0.86))[:2]
        ty = bar_top + int(height * 0.04)
        for ln in lines:
            odraw.text((int(width * 0.06), ty), ln, font=fonts["body"], fill=(248, 250, 252, 250))
            ty += int(height * 0.06)

    # Gold progress bar
    pad_x = int(width * 0.06)
    prog_y = int(height * 0.94)
    prog_w = width - 2 * pad_x
    odraw.rounded_rectangle((pad_x, prog_y, pad_x + prog_w, prog_y + 6), radius=3, fill=(255, 255, 255, 45))
    odraw.rounded_rectangle((pad_x, prog_y, pad_x + max(6, int(prog_w * global_progress)), prog_y + 6), radius=3, fill=(*accent, 240))

    out = Image.alpha_composite(cropped.convert("RGBA"), overlay).convert("RGB")
    return np.asarray(out, dtype=np.uint8)


# ---------------------------------------------------------------------------
# MP4 Video Encoder via FFmpeg
# ---------------------------------------------------------------------------
def _encode_frames_ffmpeg(
    output_path: Path,
    width: int,
    height: int,
    fps: int,
    frame_generator,
    audio_path: Optional[str] = None,
) -> Path:
    if not check_ffmpeg():
        raise RuntimeError("FFmpeg was not found in PATH. Install FFmpeg to render MP4 videos.")

    cmd = [
        "ffmpeg",
        "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{width}x{height}",
        "-pix_fmt", "rgb24",
        "-r", str(fps),
        "-i", "-",
    ]
    if audio_path and os.path.exists(audio_path):
        cmd.extend(["-i", audio_path, "-c:a", "aac", "-b:a", "192k", "-shortest"])

    cmd.extend([
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "22",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(output_path),
    ])

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for frame in frame_generator:
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg failed (code {ret}): {stderr[-400:]}")
    finally:
        if proc.stdout:
            proc.stdout.close()
        if proc.stderr:
            proc.stderr.close()
        if proc.poll() is None:
            proc.kill()

    return output_path


def render_mp4_video(
    scenes: List[Dict[str, str]],
    title: str = "Chandu Video",
    theme_name: str = "Chandu Gold Dark",
    resolution: Tuple[int, int] = (1280, 720),
    fps: int = 24,
    seconds_per_scene: float = 3.0,
    audio_path: Optional[str] = None,
    progress_callback: Optional[Callable[[float, str], None]] = None,
) -> Dict[str, Any]:
    """Render a storyboard of scenes into a real H.264 MP4 video."""
    ensure_video_dir()
    width, height = resolution
    theme = THEMES.get(theme_name, THEMES["Chandu Gold Dark"])
    base_bg = _make_gradient_bg(width, height, theme["bg_top"], theme["bg_bot"])

    scale = height / 720.0
    fonts = {
        "tag": _load_font(max(14, int(18 * scale)), bold=True),
        "title": _load_font(max(28, int(52 * scale)), bold=True),
        "body": _load_font(max(18, int(30 * scale)), bold=False),
        "footer": _load_font(max(12, int(16 * scale)), bold=True),
    }

    frames_per_scene = max(12, int(round(fps * seconds_per_scene)))
    total_frames = frames_per_scene * len(scenes)
    out_name = f"{_safe_slug(title)}-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:5]}.mp4"
    out_path = VIDEO_OUTPUT_DIR / out_name

    def _gen():
        frame_idx = 0
        for s_idx, sc in enumerate(scenes):
            for f_in_scene in range(frames_per_scene):
                local_t = f_in_scene / float(max(1, frames_per_scene - 1))
                global_p = frame_idx / float(max(1, total_frames - 1))
                yield _render_motion_scene_frame(
                    base_bg, sc, s_idx, len(scenes), local_t, global_p, theme, fonts
                )
                frame_idx += 1
                if progress_callback and (frame_idx % max(1, fps // 2) == 0 or frame_idx == total_frames):
                    progress_callback(frame_idx / float(total_frames), f"Rendering scene {s_idx + 1}/{len(scenes)}...")

    _encode_frames_ffmpeg(out_path, width, height, fps, _gen(), audio_path=audio_path)
    size_kb = round(out_path.stat().st_size / 1024.0, 2)
    meta = {
        "path": str(out_path),
        "filename": out_name,
        "title": title,
        "mode": "text_to_video",
        "theme": theme_name,
        "resolution": f"{width}x{height}",
        "fps": fps,
        "duration_sec": round(len(scenes) * seconds_per_scene, 1),
        "size_kb": size_kb,
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    out_path.with_suffix(".json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def render_images_to_mp4(
    image_items: List[Tuple[Image.Image, str]],
    title: str = "Image Slideshow",
    resolution: Tuple[int, int] = (1280, 720),
    fps: int = 24,
    seconds_per_image: float = 3.5,
    audio_path: Optional[str] = None,
    progress_callback: Optional[Callable[[float, str], None]] = None,
) -> Dict[str, Any]:
    """Render uploaded images into a smooth Ken Burns pan/zoom MP4 video."""
    ensure_video_dir()
    width, height = resolution
    scale = height / 720.0
    fonts = {"body": _load_font(max(18, int(30 * scale)), bold=True)}
    accent = (243, 198, 63)

    frames_per_img = max(12, int(round(fps * seconds_per_image)))
    total_frames = frames_per_img * len(image_items)
    out_name = f"{_safe_slug(title)}-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:5]}.mp4"
    out_path = VIDEO_OUTPUT_DIR / out_name

    def _gen():
        frame_idx = 0
        for idx, (pil_im, caption) in enumerate(image_items):
            rgb_im = pil_im.convert("RGB")
            for f_in in range(frames_per_img):
                local_t = f_in / float(max(1, frames_per_img - 1))
                global_p = frame_idx / float(max(1, total_frames - 1))
                yield _render_ken_burns_frame(rgb_im, width, height, local_t, caption, global_p, accent, fonts)
                frame_idx += 1
                if progress_callback and (frame_idx % max(1, fps // 2) == 0 or frame_idx == total_frames):
                    progress_callback(frame_idx / float(total_frames), f"Rendering image {idx + 1}/{len(image_items)}...")

    _encode_frames_ffmpeg(out_path, width, height, fps, _gen(), audio_path=audio_path)
    size_kb = round(out_path.stat().st_size / 1024.0, 2)
    meta = {
        "path": str(out_path),
        "filename": out_name,
        "title": title,
        "mode": "image_to_video",
        "resolution": f"{width}x{height}",
        "fps": fps,
        "duration_sec": round(len(image_items) * seconds_per_image, 1),
        "size_kb": size_kb,
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    out_path.with_suffix(".json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def list_generated_videos() -> List[Dict[str, Any]]:
    ensure_video_dir()
    items: List[Dict[str, Any]] = []
    for mp4 in sorted(VIDEO_OUTPUT_DIR.glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True):
        meta_file = mp4.with_suffix(".json")
        if meta_file.exists():
            try:
                data = json.loads(meta_file.read_text(encoding="utf-8"))
                data["path"] = str(mp4)
                items.append(data)
                continue
            except Exception:
                pass
        items.append({
            "path": str(mp4),
            "filename": mp4.name,
            "title": mp4.stem,
            "mode": "video",
            "size_kb": round(mp4.stat().st_size / 1024.0, 2),
            "created_at": datetime.fromtimestamp(mp4.stat().st_mtime).isoformat(timespec="seconds"),
        })
    return items

"""
Chandu AI Lab — Phase 1 Non-Linear Video Editor (NLE) & Timeline Engine
=======================================================================
Unified multi-clip timeline engine powered by FFmpeg + Pillow + NumPy:
  - Mix uploaded videos, images (Ken Burns), and AI motion scenes on one timeline
  - Frame-accurate Trim (start/end), Speed (0.25x - 4.0x), Reverse, Mute
  - Real FFmpeg `xfade` video transitions + `acrossfade` audio crossfades
  - Color Grading (Brightness, Contrast, Saturation, Sharpen, Vignette) & Cinema LUT Presets
  - Optional background music mix + automatic clip thumbnail extraction
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from PIL import Image

from core.video_engine import (
    VIDEO_OUTPUT_DIR,
    _safe_slug,
    check_ffmpeg,
    ensure_video_dir,
    render_images_to_mp4,
    render_mp4_video,
)

MEDIA_CACHE_DIR = Path("tool_outputs") / "video_media"

XFADE_TRANSITIONS: Dict[str, str] = {
    "None (Hard Cut)": "none",
    "Crossfade": "fade",
    "Fade to Black": "fadeblack",
    "Wipe Left": "wipeleft",
    "Wipe Right": "wiperight",
    "Slide Up": "slideup",
    "Slide Down": "slidedown",
    "Circle Open": "circleopen",
    "Radial Sweep": "radial",
}

COLOR_PRESETS: Dict[str, str] = {
    "Default (Natural)": "",
    "Chandu Gold": "colorbalance=rs=0.08:gs=0.04:bs=-0.08:rm=0.05:gm=0.02:bm=-0.06,eq=contrast=1.08:saturation=1.15",
    "Teal & Orange": "colorbalance=rs=-0.10:gs=0.02:bs=0.14:rh=0.14:gh=0.04:bh=-0.12,eq=contrast=1.12:saturation=1.22",
    "Noir B&W": "hue=s=0,eq=contrast=1.28:brightness=-0.03",
    "Cyber Neon": "colorbalance=rs=-0.06:gs=-0.04:bs=0.18:rh=0.12:gh=-0.05:bh=0.16,eq=contrast=1.15:saturation=1.38",
    "Vintage Film": "curves=r='0/0.06 0.5/0.52 1/0.94':g='0/0.04 0.5/0.5 1/0.92':b='0/0.08 0.5/0.46 1/0.84',eq=saturation=0.82:contrast=1.06",
}


def ensure_media_cache() -> Path:
    MEDIA_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return MEDIA_CACHE_DIR


def probe_video(video_path: str) -> Dict[str, Any]:
    """Use ffprobe to inspect duration, resolution, fps, and audio stream presence."""
    info = {"duration": 5.0, "width": 1280, "height": 720, "has_audio": False}
    if not shutil.which("ffprobe") or not os.path.exists(video_path):
        return info
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration:stream=codec_type,width,height",
        "-of", "json",
        video_path,
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        if res.returncode != 0:
            return info
        data = json.loads(res.stdout)
        dur = float(data.get("format", {}).get("duration", 5.0) or 5.0)
        info["duration"] = round(max(0.2, dur), 2)
        for strm in data.get("streams", []):
            if strm.get("codec_type") == "video":
                info["width"] = int(strm.get("width", 1280) or 1280)
                info["height"] = int(strm.get("height", 720) or 720)
            elif strm.get("codec_type") == "audio":
                info["has_audio"] = True
    except Exception:
        pass
    return info


def extract_thumbnail(media_path: str, clip_type: str = "video", at_sec: float = 0.5) -> Optional[str]:
    """Extract a 320px JPEG thumbnail for the timeline filmstrip."""
    ensure_media_cache()
    thumb_path = MEDIA_CACHE_DIR / f"thumb-{uuid.uuid4().hex[:8]}.jpg"
    try:
        if clip_type == "image":
            im = Image.open(media_path).convert("RGB")
            im.thumbnail((320, 180))
            im.save(thumb_path, format="JPEG", quality=82)
            return str(thumb_path)
        if clip_type == "video" and check_ffmpeg():
            cmd = [
                "ffmpeg", "-y",
                "-ss", str(max(0.0, at_sec)),
                "-i", media_path,
                "-frames:v", "1",
                "-vf", "scale=320:-2",
                str(thumb_path),
            ]
            res = subprocess.run(cmd, capture_output=True, timeout=15)
            if res.returncode == 0 and thumb_path.exists():
                return str(thumb_path)
    except Exception:
        pass
    return None


def _build_atempo_chain(speed: float) -> str:
    """FFmpeg atempo only accepts [0.5, 2.0] per filter, so chain them for 0.25x..4.0x."""
    s = max(0.25, min(4.0, float(speed)))
    filters: List[str] = []
    while s > 2.0:
        filters.append("atempo=2.0")
        s /= 2.0
    while s < 0.5:
        filters.append("atempo=0.5")
        s *= 2.0
    filters.append(f"atempo={s:.4f}")
    return ",".join(filters)


def _build_color_filter(grade: Dict[str, Any]) -> str:
    parts: List[str] = []
    preset_name = grade.get("preset", "Default (Natural)")
    preset_vf = COLOR_PRESETS.get(preset_name, "")
    if preset_vf:
        parts.append(preset_vf)

    brightness = float(grade.get("brightness", 0.0) or 0.0)
    contrast = float(grade.get("contrast", 1.0) or 1.0)
    saturation = float(grade.get("saturation", 1.0) or 1.0)
    if abs(brightness) > 0.005 or abs(contrast - 1.0) > 0.005 or abs(saturation - 1.0) > 0.005:
        parts.append(f"eq=brightness={brightness:.3f}:contrast={contrast:.3f}:saturation={saturation:.3f}")

    if grade.get("sharpen", False):
        parts.append("unsharp=5:5:0.8:5:5:0.0")
    if grade.get("vignette", False):
        parts.append("vignette=PI/4")

    return ",".join(parts)


def _run_ffmpeg(cmd: List[str]) -> None:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg error: {(res.stderr or res.stdout)[-500:]}")


def _normalize_clip_to_segment(
    clip: Dict[str, Any],
    out_path: Path,
    width: int,
    height: int,
    fps: int,
    color_vf: str,
    tmpdir: Path,
) -> float:
    """
    Convert any timeline clip (video, image, motion_scene) into a normalized MP4 segment
    at exact (width, height, fps, yuv420p) + stereo 44.1kHz AAC audio so xfade joins seamlessly.
    Returns the final segment duration in seconds.
    """
    ctype = clip["type"]
    speed = max(0.25, min(4.0, float(clip.get("speed", 1.0) or 1.0)))
    reverse = bool(clip.get("reverse", False))
    mute = bool(clip.get("mute", False))
    vo_path = clip.get("voiceover_path")
    has_vo = bool(vo_path and os.path.exists(vo_path))

    if ctype == "motion_scene":
        raw_dur = max(1.0, float(clip.get("duration", 3.0) or 3.0))
        meta = render_mp4_video(
            scenes=[{"tag": clip.get("tag", "SCENE"), "title": clip.get("title", ""), "body": clip.get("body", "")}],
            title=f"seg-{clip['id']}",
            theme_name=clip.get("theme", "Chandu Gold Dark"),
            resolution=(width, height),
            fps=fps,
            seconds_per_scene=raw_dur,
        )
        src_path = Path(meta["path"])
        try:
            vf_parts = [f"fps={fps}", "format=yuv420p"]
            if color_vf:
                vf_parts.append(color_vf)
            if has_vo:
                cmd = [
                    "ffmpeg", "-y",
                    "-i", str(src_path),
                    "-i", str(vo_path),
                    "-map", "0:v:0", "-map", "1:a:0",
                    "-vf", ",".join(vf_parts),
                    "-af", f"aresample=44100,apad=whole_dur={raw_dur:.3f}",
                    "-t", f"{raw_dur:.3f}",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-ac", "2", "-ar", "44100", "-b:a", "192k",
                    str(out_path),
                ]
            else:
                cmd = [
                    "ffmpeg", "-y",
                    "-i", str(src_path),
                    "-f", "lavfi", "-t", f"{raw_dur:.3f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                    "-vf", ",".join(vf_parts),
                    "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-shortest",
                    str(out_path),
                ]
            _run_ffmpeg(cmd)
        finally:
            src_path.unlink(missing_ok=True)
            src_path.with_suffix(".json").unlink(missing_ok=True)
        return probe_video(str(out_path))["duration"]

    if ctype == "image":
        raw_dur = max(1.0, float(clip.get("duration", 3.0) or 3.0))
        pil_im = Image.open(clip["path"]).convert("RGB")
        meta = render_images_to_mp4(
            image_items=[(pil_im, clip.get("caption", ""))],
            title=f"img-{clip['id']}",
            resolution=(width, height),
            fps=fps,
            seconds_per_image=raw_dur,
        )
        src_path = Path(meta["path"])
        try:
            vf_parts = [f"fps={fps}", "format=yuv420p"]
            if color_vf:
                vf_parts.append(color_vf)
            if has_vo:
                cmd = [
                    "ffmpeg", "-y",
                    "-i", str(src_path),
                    "-i", str(vo_path),
                    "-map", "0:v:0", "-map", "1:a:0",
                    "-vf", ",".join(vf_parts),
                    "-af", f"aresample=44100,apad=whole_dur={raw_dur:.3f}",
                    "-t", f"{raw_dur:.3f}",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-ac", "2", "-ar", "44100", "-b:a", "192k",
                    str(out_path),
                ]
            else:
                cmd = [
                    "ffmpeg", "-y",
                    "-i", str(src_path),
                    "-f", "lavfi", "-t", f"{raw_dur:.3f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                    "-vf", ",".join(vf_parts),
                    "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-shortest",
                    str(out_path),
                ]
            _run_ffmpeg(cmd)
        finally:
            src_path.unlink(missing_ok=True)
            src_path.with_suffix(".json").unlink(missing_ok=True)
        return probe_video(str(out_path))["duration"]

    if ctype in ("code_typing", "metric_chart"):
        from core.video_fx import render_code_typing_mp4, render_metric_chart_mp4

        raw_dur = max(1.0, float(clip.get("duration", 4.0) or 4.0))
        if ctype == "code_typing":
            src_path = render_code_typing_mp4(
                code_text=clip.get("code", "print('Hello Chandu AI Lab')"),
                window_title=clip.get("window_title", "chandu_ai_lab.py"),
                resolution=(width, height),
                fps=fps,
                duration_sec=raw_dur,
            )
        else:
            src_path = render_metric_chart_mp4(
                chart_title=clip.get("title", "Chandu AI Lab Metrics"),
                metrics_spec=clip.get("metrics", "Brain:117, OLAP:64, GameLab:42, Video:31"),
                resolution=(width, height),
                fps=fps,
                duration_sec=raw_dur,
            )
        try:
            vf_parts = [f"fps={fps}", "format=yuv420p"]
            if color_vf:
                vf_parts.append(color_vf)
            if has_vo:
                cmd = [
                    "ffmpeg", "-y",
                    "-i", str(src_path),
                    "-i", str(vo_path),
                    "-map", "0:v:0", "-map", "1:a:0",
                    "-vf", ",".join(vf_parts),
                    "-af", f"aresample=44100,apad=whole_dur={raw_dur:.3f}",
                    "-t", f"{raw_dur:.3f}",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-ac", "2", "-ar", "44100", "-b:a", "192k",
                    str(out_path),
                ]
            else:
                cmd = [
                    "ffmpeg", "-y",
                    "-i", str(src_path),
                    "-f", "lavfi", "-t", f"{raw_dur:.3f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                    "-vf", ",".join(vf_parts),
                    "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-shortest",
                    str(out_path),
                ]
            _run_ffmpeg(cmd)
        finally:
            src_path.unlink(missing_ok=True)
        return probe_video(str(out_path))["duration"]

    # Video clip: trim + scale/pad + speed + reverse + color grading + audio normalize
    src = clip["path"]
    src_info = probe_video(src)
    start_s = max(0.0, float(clip.get("start_sec", 0.0) or 0.0))
    end_s = float(clip.get("end_sec", src_info["duration"]) or src_info["duration"])
    if end_s <= start_s + 0.15:
        end_s = min(src_info["duration"], start_s + 1.0)
    trimmed_dur = max(0.2, end_s - start_s)
    expected_dur = max(0.2, trimmed_dur / speed)

    vf_parts = [
        f"scale={width}:{height}:force_original_aspect_ratio=decrease",
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black",
        f"setpts=(PTS-STARTPTS)/{speed:.4f}",
        f"fps={fps}",
        "setsar=1",
    ]
    if reverse:
        vf_parts.append("reverse")
    if color_vf:
        vf_parts.append(color_vf)
    vf_parts.append("format=yuv420p")

    has_audio = src_info["has_audio"] and not mute
    if has_audio:
        af_parts = [_build_atempo_chain(speed)]
        if reverse:
            af_parts.append("areverse")
        af_parts.append("aresample=44100")
        cmd = [
            "ffmpeg", "-y",
            "-ss", f"{start_s:.3f}",
            "-t", f"{trimmed_dur:.3f}",
            "-i", src,
            "-vf", ",".join(vf_parts),
            "-af", ",".join(af_parts),
            "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ac", "2", "-ar", "44100", "-b:a", "192k",
            str(out_path),
        ]
    else:
        cmd = [
            "ffmpeg", "-y",
            "-ss", f"{start_s:.3f}",
            "-t", f"{trimmed_dur:.3f}",
            "-i", src,
            "-f", "lavfi", "-t", f"{expected_dur:.3f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
            "-map", "0:v:0", "-map", "1:a:0",
            "-vf", ",".join(vf_parts),
            "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ac", "2", "-ar", "44100", "-b:a", "192k", "-shortest",
            str(out_path),
        ]

    _run_ffmpeg(cmd)
    return probe_video(str(out_path))["duration"]


def render_timeline_project(
    clips: List[Dict[str, Any]],
    title: str = "CK Lab Edit",
    resolution: Tuple[int, int] = (1280, 720),
    fps: int = 24,
    color_grade: Optional[Dict[str, Any]] = None,
    bg_music_path: Optional[str] = None,
    bg_music_volume: float = 0.35,
    auto_duck: bool = True,
    srt_content: str = "",
    caption_style: str = "Reels Gold Bold",
    karaoke_captions: bool = False,
    overlays: Optional[Dict[str, Any]] = None,
    pip_config: Optional[Dict[str, Any]] = None,
    progress_callback: Optional[Callable[[float, str], None]] = None,
) -> Dict[str, Any]:
    """
    Render a full multi-clip NLE timeline with trim, speed, reverse, color grading,
    FFmpeg xfade transitions, audio crossfades, and optional background music.
    """
    if not check_ffmpeg():
        raise RuntimeError("FFmpeg not found in PATH.")
    if not clips:
        raise ValueError("Timeline has no clips to render.")

    ensure_video_dir()
    width, height = resolution
    color_vf = _build_color_filter(color_grade or {})

    out_name = f"{_safe_slug(title)}-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:5]}.mp4"
    out_path = VIDEO_OUTPUT_DIR / out_name

    with tempfile.TemporaryDirectory() as tmp_str:
        tmpdir = Path(tmp_str)
        seg_paths: List[Path] = []
        seg_durs: List[float] = []

        # 1. Normalize every clip into uniform segment MP4
        for idx, clip in enumerate(clips):
            if progress_callback:
                progress_callback((idx / float(len(clips) + 1)) * 0.65, f"Processing clip {idx + 1}/{len(clips)} ({clip.get('label', clip['type'])})...")
            seg_p = tmpdir / f"seg_{idx:03d}.mp4"
            dur = _normalize_clip_to_segment(clip, seg_p, width, height, fps, color_vf, tmpdir)
            seg_paths.append(seg_p)
            seg_durs.append(dur)

        # 2. Stitch segments using real FFmpeg xfade + acrossfade transitions
        if progress_callback:
            progress_callback(0.75, "Applying transitions & stitching timeline...")

        stitched_path = tmpdir / "stitched.mp4"
        if len(seg_paths) == 1:
            shutil.copy2(seg_paths[0], stitched_path)
        else:
            inputs: List[str] = []
            for sp in seg_paths:
                inputs.extend(["-i", str(sp)])

            v_chains: List[str] = []
            a_chains: List[str] = []
            prev_v = "[0:v]"
            prev_a = "[0:a]"
            cum_dur = seg_durs[0]

            for i in range(1, len(seg_paths)):
                trans_label = clips[i - 1].get("transition", "Crossfade")
                trans_name = XFADE_TRANSITIONS.get(trans_label, "fade")
                req_tdur = float(clips[i - 1].get("transition_dur", 0.6) or 0.6)
                # Ensure transition never exceeds half of either clip
                tdur = min(req_tdur, max(0.1, min(cum_dur, seg_durs[i]) * 0.45))

                out_v = f"[v{i}]"
                out_a = f"[a{i}]"

                if trans_name == "none":
                    v_chains.append(f"{prev_v}[{i}:v]concat=n=2:v=1:a=0{out_v}")
                    a_chains.append(f"{prev_a}[{i}:a]concat=n=2:v=0:a=1{out_a}")
                    cum_dur = cum_dur + seg_durs[i]
                else:
                    offset = max(0.05, cum_dur - tdur)
                    v_chains.append(f"{prev_v}[{i}:v]xfade=transition={trans_name}:duration={tdur:.3f}:offset={offset:.3f}{out_v}")
                    a_chains.append(f"{prev_a}[{i}:a]acrossfade=d={tdur:.3f}:c1=tri:c2=tri{out_a}")
                    cum_dur = cum_dur + seg_durs[i] - tdur

                prev_v = out_v
                prev_a = out_a

            filter_complex = ";".join(v_chains + a_chains)
            cmd = [
                "ffmpeg", "-y",
                *inputs,
                "-filter_complex", filter_complex,
                "-map", prev_v,
                "-map", prev_a,
                "-c:v", "libx264", "-preset", "fast", "-crf", "21", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k",
                "-movflags", "+faststart",
                str(stitched_path),
            ]
            _run_ffmpeg(cmd)

        # 3. Optional background music mixing (with Phase 2 Auto-Ducking)
        mixed_path = tmpdir / "mixed.mp4"
        if bg_music_path and os.path.exists(bg_music_path):
            from core.video_audio import mix_audio_with_ducking

            if progress_callback:
                progress_callback(0.84, "Mixing background music with Auto-Ducking..." if auto_duck else "Mixing background music...")
            mix_audio_with_ducking(
                stitched_path,
                bg_music_path,
                mixed_path,
                music_volume=bg_music_volume,
                auto_duck=auto_duck,
            )
        else:
            shutil.copy2(stitched_path, mixed_path)

        # 4. Optional Phase 5 PiP / Split-Screen Compositing
        pip_path = tmpdir / "pip.mp4"
        pc = pip_config or {}
        if pc.get("secondary_path") and os.path.exists(str(pc.get("secondary_path"))):
            from core.video_fx import apply_pip_or_split_ffmpeg

            if progress_callback:
                progress_callback(0.86, f"Compositing {pc.get('layout', 'Picture-in-Picture')}...")
            apply_pip_or_split_ffmpeg(
                mixed_path,
                str(pc["secondary_path"]),
                pip_path,
                width=width,
                height=height,
                layout=pc.get("layout", "Picture-in-Picture (Bottom-Right)"),
                pip_scale=float(pc.get("pip_scale", 0.28) or 0.28),
            )
        else:
            shutil.copy2(mixed_path, pip_path)

        # 5. Optional Phase 3 Overlays (Logo Watermark + Lower-Third)
        overlaid_path = tmpdir / "overlaid.mp4"
        ov = overlays or {}
        if ov.get("logo_path") or (ov.get("lower_third_name") or "").strip():
            from core.video_fx import apply_overlays_ffmpeg

            if progress_callback:
                progress_callback(0.90, "Applying Logo Watermark & Lower-Third overlays...")
            apply_overlays_ffmpeg(
                pip_path,
                overlaid_path,
                width=width,
                height=height,
                logo_path=ov.get("logo_path"),
                logo_corner=ov.get("logo_corner", "Top-Right"),
                logo_width=int(ov.get("logo_width", 120) or 120),
                logo_opacity=float(ov.get("logo_opacity", 0.85) or 0.85),
                lower_third_name=ov.get("lower_third_name", ""),
                lower_third_sub=ov.get("lower_third_sub", ""),
                lower_third_duration=float(ov.get("lower_third_duration", 5.0) or 5.0),
            )
        else:
            shutil.copy2(pip_path, overlaid_path)

        # 6. Optional Phase 2/5 Burned-in Subtitles (Word-by-Word Karaoke ASS or SRT)
        if karaoke_captions:
            from core.video_audio import build_karaoke_ass_from_timeline, burn_ass_subtitles_ffmpeg

            if progress_callback:
                progress_callback(0.95, "Burning Word-by-Word Gold Karaoke captions...")
            ass_text = build_karaoke_ass_from_timeline(clips, width=width, height=height)
            burn_ass_subtitles_ffmpeg(overlaid_path, ass_text, out_path)
        elif srt_content and srt_content.strip():
            from core.video_audio import burn_subtitles_ffmpeg

            if progress_callback:
                progress_callback(0.95, f"Burning '{caption_style}' captions into video...")
            burn_subtitles_ffmpeg(overlaid_path, srt_content, out_path, style_name=caption_style)
        else:
            shutil.copy2(overlaid_path, out_path)

    if progress_callback:
        progress_callback(1.0, "Export complete!")

    final_info = probe_video(str(out_path))
    size_kb = round(out_path.stat().st_size / 1024.0, 2)
    meta = {
        "path": str(out_path),
        "filename": out_name,
        "title": title,
        "mode": "nle_timeline",
        "clips": len(clips),
        "resolution": f"{width}x{height}",
        "fps": fps,
        "duration_sec": final_info["duration"],
        "size_kb": size_kb,
        "color_preset": (color_grade or {}).get("preset", "Default (Natural)"),
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    out_path.with_suffix(".json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta

"""
Chandu AI Lab — Video Studio Phase 2: Audio Studio, Offline TTS & Auto-Captions
===============================================================================
  - Offline AI Voiceover: Windows built-in SAPI TTS (zero-install), Piper CLI, or Kokoro API
  - Auto-Ducking Audio Mixer: FFmpeg `sidechaincompress` lowers music while voiceover speaks
  - Auto-Captions: Timeline-to-SRT generator + Whisper Video-to-SRT + FFmpeg ASS Burn-in
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests

from core.video_project import MEDIA_CACHE_DIR, ensure_media_cache, probe_video

CAPTION_STYLES: Dict[str, str] = {
    "Reels Gold Bold": "FontName=Arial,FontSize=24,Bold=1,PrimaryColour=&H003FC6F3,OutlineColour=&H00000000,BackColour=&H88000000,BorderStyle=4,Outline=2,Shadow=0,Alignment=2,MarginV=34",
    "Cinema Clean": "FontName=Arial,FontSize=21,Bold=0,PrimaryColour=&H00FFFFFF,OutlineColour=&H00101010,BackColour=&H66000000,BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV=28",
    "Shorts Impact White": "FontName=Arial,FontSize=26,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BackColour=&H99000000,BorderStyle=4,Outline=2,Shadow=0,Alignment=2,MarginV=42",
    "Cyber Cyan": "FontName=Arial,FontSize=23,Bold=1,PrimaryColour=&H00F8BD38,OutlineColour=&H00180820,BackColour=&H88080818,BorderStyle=4,Outline=2,Shadow=0,Alignment=2,MarginV=32",
}


def list_windows_voices() -> List[str]:
    """Return installed Windows SAPI offline voices."""
    if os.name != "nt":
        return []
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$s.GetInstalledVoices() | ForEach-Object { $_.VoiceInfo.Name }"
    )
    try:
        res = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=10)
        if res.returncode == 0:
            voices = [ln.strip() for ln in res.stdout.splitlines() if ln.strip()]
            return voices
    except Exception:
        pass
    return []


def generate_tts_voiceover(
    text: str,
    engine: str = "Windows Offline TTS",
    voice: str = "",
    rate: int = 0,
    piper_exe: str = "piper",
    kokoro_url: str = "http://127.0.0.1:8880/v1/audio/speech",
) -> Tuple[str, float]:
    """
    Generate spoken WAV narration offline.
    Returns `(wav_path, duration_sec)`.
    """
    cleaned = re.sub(r"\s+", " ", str(text or "")).strip()
    if not cleaned:
        raise ValueError("Narration text is empty.")

    ensure_media_cache()
    wav_path = MEDIA_CACHE_DIR / f"vo-{uuid.uuid4().hex[:8]}.wav"

    if engine == "Windows Offline TTS":
        if os.name != "nt":
            raise RuntimeError("Windows Offline TTS is only available on Windows.")
        safe_txt = cleaned.replace("'", "''")
        safe_out = str(wav_path.resolve()).replace("'", "''")
        voice_cmd = f"$s.SelectVoice('{voice.replace(chr(39), chr(39)*2)}'); " if voice.strip() else ""
        rate_val = max(-5, min(5, int(rate)))
        ps = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"{voice_cmd}"
            f"$s.Rate = {rate_val}; "
            f"$s.SetOutputToWaveFile('{safe_out}'); "
            f"$s.Speak('{safe_txt}'); "
            "$s.Dispose();"
        )
        res = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=45)
        if res.returncode != 0 or not wav_path.exists():
            raise RuntimeError(f"Windows TTS failed: {(res.stderr or res.stdout).strip()}")

    elif engine == "Piper CLI":
        if not voice.strip():
            raise ValueError("Provide a Piper .onnx voice model path.")
        res = subprocess.run(
            [piper_exe.strip() or "piper", "--model", voice.strip(), "--output_file", str(wav_path)],
            input=cleaned,
            capture_output=True,
            text=True,
            timeout=60,
        )
        if res.returncode != 0 or not wav_path.exists():
            raise RuntimeError(f"Piper TTS failed: {(res.stderr or res.stdout).strip()}")

    elif engine == "Kokoro Local API":
        resp = requests.post(
            kokoro_url.strip(),
            json={"model": "kokoro", "input": cleaned, "voice": voice.strip() or "af_heart", "response_format": "wav"},
            timeout=60,
        )
        resp.raise_for_status()
        wav_path.write_bytes(resp.content)
    else:
        raise ValueError(f"Unsupported TTS engine: {engine}")

    dur = probe_video(str(wav_path))["duration"]
    return str(wav_path), dur


# ---------------------------------------------------------------------------
# SRT Subtitle Generation & Whisper Video Transcription
# ---------------------------------------------------------------------------
def _fmt_srt_time(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hrs, rem = divmod(ms_total, 3600000)
    mins, rem = divmod(rem, 60000)
    secs, ms = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def build_srt_from_timeline(clips: List[Dict[str, Any]]) -> str:
    """
    Generate timed .srt captions automatically from timeline clips' narration/body/caption text,
    accounting for clip speeds and xfade transition overlaps.
    """
    entries: List[str] = []
    cursor = 0.0
    idx_counter = 1

    for i, clip in enumerate(clips):
        if clip["type"] == "video":
            raw_d = max(0.2, float(clip.get("end_sec", clip.get("source_duration", 3.0))) - float(clip.get("start_sec", 0.0)))
            dur = raw_d / max(0.25, float(clip.get("speed", 1.0) or 1.0))
            text = str(clip.get("narration") or clip.get("caption") or "").strip()
        elif clip["type"] == "image":
            dur = max(0.5, float(clip.get("duration", 3.5) or 3.5))
            text = str(clip.get("narration") or clip.get("caption") or "").strip()
        else:
            dur = max(0.5, float(clip.get("duration", 3.0) or 3.0))
            text = str(clip.get("narration") or clip.get("body") or clip.get("title") or "").strip()

        if text:
            # Split long text into 2 balanced caption chunks if > 10 words
            words = text.split()
            chunks = [" ".join(words)] if len(words) <= 10 else [
                " ".join(words[: len(words) // 2]),
                " ".join(words[len(words) // 2 :]),
            ]
            chunk_dur = dur / len(chunks)
            for ci, ch in enumerate(chunks):
                t0 = cursor + ci * chunk_dur
                t1 = max(t0 + 0.25, t0 + chunk_dur - 0.06)
                entries.append(f"{idx_counter}\n{_fmt_srt_time(t0)} --> {_fmt_srt_time(t1)}\n{ch}\n")
                idx_counter += 1

        # Advance timeline cursor accounting for xfade overlap
        trans_name = clip.get("transition", "Crossfade")
        tdur = 0.0 if (trans_name == "None (Hard Cut)" or i == len(clips) - 1) else min(float(clip.get("transition_dur", 0.6) or 0.6), dur * 0.45)
        cursor = max(0.0, cursor + dur - tdur)

    return "\n".join(entries).strip()


def transcribe_video_to_srt(video_path: str, model_size: str = "tiny") -> Tuple[str, str]:
    """Extract 16kHz mono WAV from a video via FFmpeg and transcribe with local Whisper into .srt."""
    from core.voice_engine import transcribe_audio_bytes

    if not shutil.which("ffmpeg"):
        raise RuntimeError("FFmpeg is required to extract audio for transcription.")

    dur = probe_video(video_path)["duration"]
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        wav_path = tmp.name

    try:
        cmd = [
            "ffmpeg", "-y", "-i", video_path,
            "-vn", "-ac", "1", "-ar", "16000", "-f", "wav", wav_path,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if res.returncode != 0:
            raise RuntimeError(f"Audio extraction failed: {(res.stderr or res.stdout)[-300:]}")
        transcript, backend = transcribe_audio_bytes(Path(wav_path).read_bytes(), model_size=model_size)
    finally:
        if os.path.exists(wav_path):
            os.remove(wav_path)

    if not transcript.strip():
        return "", backend

    # Split transcript into timed caption sentences across the video duration
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", transcript.strip()) if s.strip()]
    if not sents:
        sents = [transcript.strip()]
    seg_dur = max(0.8, dur / len(sents))
    lines = []
    for idx, sent in enumerate(sents, 1):
        t0 = (idx - 1) * seg_dur
        t1 = min(dur, idx * seg_dur - 0.05)
        lines.append(f"{idx}\n{_fmt_srt_time(t0)} --> {_fmt_srt_time(max(t0 + 0.3, t1))}\n{sent}\n")
    return "\n".join(lines).strip(), backend


# ---------------------------------------------------------------------------
# FFmpeg Subtitle Burn-in & Auto-Ducking Audio Mix
# ---------------------------------------------------------------------------
def _escape_ffmpeg_sub_path(path: Path) -> str:
    """Escape Windows path for FFmpeg `subtitles` filter (forward slashes + escaped drive colon)."""
    s = str(path.resolve()).replace("\\", "/")
    s = s.replace(":", "\\:").replace("'", "\\'")
    return s


def burn_subtitles_ffmpeg(
    input_mp4: Path,
    srt_content: str,
    output_mp4: Path,
    style_name: str = "Reels Gold Bold",
) -> Path:
    """Burn styled .srt captions directly into an MP4 video via FFmpeg."""
    if not srt_content.strip():
        shutil.copy2(input_mp4, output_mp4)
        return output_mp4

    style = CAPTION_STYLES.get(style_name, CAPTION_STYLES["Reels Gold Bold"])
    with tempfile.NamedTemporaryFile("w", suffix=".srt", delete=False, encoding="utf-8") as sf:
        sf.write(srt_content)
        srt_path = Path(sf.name)

    try:
        esc = _escape_ffmpeg_sub_path(srt_path)
        vf = f"subtitles='{esc}':force_style='{style}'"
        cmd = [
            "ffmpeg", "-y",
            "-i", str(input_mp4),
            "-vf", vf,
            "-c:v", "libx264", "-preset", "fast", "-crf", "21", "-pix_fmt", "yuv420p",
            "-c:a", "copy",
            "-movflags", "+faststart",
            str(output_mp4),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"Subtitle burn-in failed: {(res.stderr or res.stdout)[-400:]}")
    finally:
        srt_path.unlink(missing_ok=True)

    return output_mp4


def _fmt_ass_time(seconds: float) -> str:
    cs_total = max(0, int(round(seconds * 100)))
    hrs, rem = divmod(cs_total, 360000)
    mins, rem = divmod(rem, 6000)
    secs, cs = divmod(rem, 100)
    return f"{hrs}:{mins:02d}:{secs:02d}.{cs:02d}"


def build_karaoke_ass_from_timeline(
    clips: List[Dict[str, Any]],
    width: int = 1280,
    height: int = 720,
) -> str:
    """
    Phase 5: Build a CapCut/Reels-style Word-by-Word Gold Karaoke .ASS subtitle file.
    Each word highlights progressively in Chandu Gold (&H003FC6F3) using native ASS \\kf tags.
    """
    font_size = max(26, int(round(height * 0.056)))
    margin_v = max(44, int(round(height * 0.095)))
    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        f"PlayResX: {width}\n"
        f"PlayResY: {height}\n"
        "WrapStyle: 2\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        # PrimaryColour = Gold (highlighted), SecondaryColour = Crisp White (before spoken)
        f"Style: Karaoke,Arial,{font_size},&H003FC6F3,&H00FFFFFF,&H00000000,&H99000000,"
        f"-1,0,0,0,100,100,0,0,1,3,1,2,40,40,{margin_v},1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )

    events: List[str] = []
    cursor = 0.0

    for i, clip in enumerate(clips):
        if clip["type"] == "video":
            raw_d = max(0.2, float(clip.get("end_sec", clip.get("source_duration", 3.0))) - float(clip.get("start_sec", 0.0)))
            dur = raw_d / max(0.25, float(clip.get("speed", 1.0) or 1.0))
            text = str(clip.get("narration") or clip.get("caption") or "").strip()
        elif clip["type"] == "image":
            dur = max(0.5, float(clip.get("duration", 3.5) or 3.5))
            text = str(clip.get("narration") or clip.get("caption") or "").strip()
        else:
            dur = max(0.5, float(clip.get("duration", 3.0) or 3.0))
            text = str(clip.get("narration") or clip.get("body") or clip.get("title") or "").strip()

        words = [w for w in text.split() if w]
        if words:
            # Group into punchy 5-word karaoke phrases
            group_size = 5
            groups = [words[j : j + group_size] for j in range(0, len(words), group_size)]
            g_dur = dur / len(groups)
            for gi, grp in enumerate(groups):
                t0 = cursor + gi * g_dur
                t1 = max(t0 + 0.25, t0 + g_dur - 0.04)
                word_cs = max(8, int(round(((t1 - t0) * 100) / len(grp))))
                karaoke_line = " ".join(f"{{\\kf{word_cs}}}{w.replace('{', '').replace('}', '')}" for w in grp)
                events.append(f"Dialogue: 0,{_fmt_ass_time(t0)},{_fmt_ass_time(t1)},Karaoke,,0,0,0,,{karaoke_line}")

        trans_name = clip.get("transition", "Crossfade")
        tdur = 0.0 if (trans_name == "None (Hard Cut)" or i == len(clips) - 1) else min(float(clip.get("transition_dur", 0.6) or 0.6), dur * 0.45)
        cursor = max(0.0, cursor + dur - tdur)

    return header + "\n".join(events) + "\n"


def burn_ass_subtitles_ffmpeg(input_mp4: Path, ass_content: str, output_mp4: Path) -> Path:
    """Burn a styled .ASS (including Karaoke word-by-word) subtitle file into MP4."""
    if not ass_content.strip():
        shutil.copy2(input_mp4, output_mp4)
        return output_mp4

    with tempfile.NamedTemporaryFile("w", suffix=".ass", delete=False, encoding="utf-8") as af:
        af.write(ass_content)
        ass_path = Path(af.name)

    try:
        esc = _escape_ffmpeg_sub_path(ass_path)
        cmd = [
            "ffmpeg", "-y",
            "-i", str(input_mp4),
            "-vf", f"ass='{esc}'",
            "-c:v", "libx264", "-preset", "fast", "-crf", "21", "-pix_fmt", "yuv420p",
            "-c:a", "copy",
            "-movflags", "+faststart",
            str(output_mp4),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"Karaoke ASS burn-in failed: {(res.stderr or res.stdout)[-400:]}")
    finally:
        ass_path.unlink(missing_ok=True)

    return output_mp4


def mix_audio_with_ducking(
    video_in: Path,
    bg_music_path: str,
    video_out: Path,
    music_volume: float = 0.30,
    auto_duck: bool = True,
    fade_sec: float = 1.2,
) -> Path:
    """
    Mix background music with video/voiceover audio.
    When `auto_duck=True`, uses FFmpeg `sidechaincompress` so music smoothly ducks
    whenever voiceover/speech is present!
    """
    dur = probe_video(str(video_in))["duration"]
    vol = max(0.05, min(1.2, float(music_volume)))
    fade_out_start = max(0.0, dur - fade_sec)

    if auto_duck:
        fc = (
            f"[0:a]asplit=2[vo_main][vo_sc];"
            f"[1:a]volume={vol:.2f},afade=t=in:st=0:d={fade_sec:.2f},afade=t=out:st={fade_out_start:.2f}:d={fade_sec:.2f}[bgm_raw];"
            f"[bgm_raw][vo_sc]sidechaincompress=threshold=0.03:ratio=8:attack=40:release=350[bgm_ducked];"
            f"[vo_main][bgm_ducked]amix=inputs=2:duration=first:dropout_transition=2:normalize=0[aout]"
        )
    else:
        fc = (
            f"[1:a]volume={vol:.2f},afade=t=in:st=0:d={fade_sec:.2f},afade=t=out:st={fade_out_start:.2f}:d={fade_sec:.2f}[bgm];"
            f"[0:a][bgm]amix=inputs=2:duration=first:dropout_transition=2:normalize=0[aout]"
        )

    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_in),
        "-stream_loop", "-1", "-i", bg_music_path,
        "-filter_complex", fc,
        "-map", "0:v:0",
        "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        str(video_out),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Audio ducking mix failed: {(res.stderr or res.stdout)[-400:]}")
    return video_out

"""
Local Voice Input & Whisper Transcription Engine for Chandu AI Lab.
Transcribes WAV audio recorded via Streamlit's `st.audio_input()` completely locally:
  1. faster-whisper (if installed)
  2. openai-whisper (if installed)
  3. HuggingFace transformers Whisper pipeline (`openai/whisper-tiny`, uses installed torch/transformers)
"""

from __future__ import annotations

import io
import os
import tempfile
import wave
from typing import Tuple

import numpy as np


def _decode_wav_bytes(audio_bytes: bytes) -> Tuple[np.ndarray, int]:
    """Decode PCM WAV bytes into float32 mono numpy array + sample rate (no ffmpeg needed)."""
    with wave.open(io.BytesIO(audio_bytes), "rb") as wf:
        n_channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        sr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())

    if sampwidth == 2:
        data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif sampwidth == 4:
        data = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
    else:
        data = np.frombuffer(raw, dtype=np.uint8).astype(np.float32) / 128.0 - 1.0

    if n_channels > 1:
        data = data.reshape(-1, n_channels).mean(axis=1)
    return data, sr


def _resample_linear(audio: np.ndarray, orig_sr: int, target_sr: int = 16000) -> np.ndarray:
    if orig_sr == target_sr or len(audio) == 0:
        return audio
    ratio = target_sr / float(orig_sr)
    new_len = max(1, int(round(len(audio) * ratio)))
    old_idx = np.linspace(0, len(audio) - 1, num=len(audio))
    new_idx = np.linspace(0, len(audio) - 1, num=new_len)
    return np.interp(new_idx, old_idx, audio).astype(np.float32)


def transcribe_audio_bytes(
    audio_bytes: bytes,
    model_size: str = "tiny",
    language: str | None = None,
) -> Tuple[str, str]:
    """
    Transcribe recorded WAV audio locally with Whisper.
    Returns `(transcript_text, backend_name)`.
    """
    if not audio_bytes:
        return "", "none"

    # 1. Try faster-whisper
    try:
        from faster_whisper import WhisperModel  # type: ignore

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp.write(audio_bytes)
            tmp_path = tmp.name
        try:
            model = WhisperModel(model_size, device="cpu", compute_type="int8")
            segments, _ = model.transcribe(tmp_path, language=language)
            text = " ".join(seg.text.strip() for seg in segments).strip()
            return text, f"faster-whisper ({model_size})"
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    except ImportError:
        pass
    except Exception:
        pass

    # 2. Try openai-whisper
    try:
        import whisper  # type: ignore

        audio, sr = _decode_wav_bytes(audio_bytes)
        audio_16k = _resample_linear(audio, sr, 16000)
        model = whisper.load_model(model_size)
        opts = {"fp16": False}
        if language:
            opts["language"] = language
        result = model.transcribe(audio_16k, **opts)
        return str(result.get("text", "")).strip(), f"openai-whisper ({model_size})"
    except ImportError:
        pass
    except Exception:
        pass

    # 3. Fallback: HuggingFace transformers Whisper pipeline (uses existing torch/transformers)
    try:
        from transformers import pipeline  # type: ignore

        audio, sr = _decode_wav_bytes(audio_bytes)
        audio_16k = _resample_linear(audio, sr, 16000)
        asr = pipeline("automatic-speech-recognition", model=f"openai/whisper-{model_size}")
        out = asr({"array": audio_16k, "sampling_rate": 16000})
        return str(out.get("text", "")).strip(), f"transformers whisper-{model_size}"
    except Exception as exc:
        raise RuntimeError(
            "Local Whisper transcription requires either `faster-whisper`, `openai-whisper`, "
            f"or a cached `openai/whisper-{model_size}` model in HuggingFace cache. Details: {exc}"
        ) from exc

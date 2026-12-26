"""Deterministic, stdlib-only acoustic measurements for WAV artifacts.

Explicitly documents calculation methods and limitations. Never equates
amplitude/RMS energy with emotional expression or pronunciation quality.
"""

from pathlib import Path
from typing import Any, Dict, List
import math
import struct
import wave


def measure_wav_acoustics(
    path: Path,
    *,
    silence_threshold_rms: float = 0.01,
    frame_ms: int = 50,
) -> Dict[str, Any]:
    if not path.is_file():
        return {"available": False, "error": "Audio file not found."}
    if path.suffix.lower() != ".wav":
        return {"available": False, "error": "Acoustic measurement currently supports WAV only."}

    try:
        with wave.open(str(path), "rb") as wf:
            channels = wf.getnchannels()
            sample_width = wf.getsampwidth()
            sample_rate = wf.getframerate()
            frame_count = wf.getnframes()
            raw = wf.readframes(frame_count)
    except Exception as exc:
        return {"available": False, "error": f"Could not read WAV header: {type(exc).__name__}"}

    if sample_rate <= 0 or frame_count <= 0 or sample_width not in (1, 2):
        return {
            "available": False,
            "error": "Unsupported WAV format (expected 8-bit or 16-bit PCM).",
            "sample_rate": sample_rate,
            "channels": channels,
        }

    if sample_width == 2:
        total_samples = len(raw) // 2
        samples = struct.unpack(f"<{total_samples}h", raw[: total_samples * 2])
        scale = 32768.0
    else:
        samples = tuple(b - 128 for b in raw)
        scale = 128.0

    # Downmix interleaved channels to mono float [-1, 1]
    mono: List[float] = []
    if channels == 1:
        mono = [s / scale for s in samples]
    else:
        for i in range(0, len(samples) - channels + 1, channels):
            mono.append(sum(samples[i : i + channels]) / (channels * scale))

    duration_s = round(frame_count / float(sample_rate), 3)
    if not mono:
        return {"available": False, "error": "Empty PCM stream."}

    mean_sq = sum(x * x for x in mono) / len(mono)
    overall_rms = math.sqrt(mean_sq)
    peak = max(abs(x) for x in mono)

    # Frame-level RMS for silence intervals & volume variation
    win_size = max(1, int(sample_rate * (frame_ms / 1000.0)))
    frame_rms_list: List[float] = []
    silent_frames = 0
    silence_intervals: List[Dict[str, float]] = []
    in_silence = False
    silence_start_s = 0.0

    for idx, start in enumerate(range(0, len(mono), win_size)):
        chunk = mono[start : start + win_size]
        if not chunk:
            continue
        rms = math.sqrt(sum(x * x for x in chunk) / len(chunk))
        frame_rms_list.append(rms)
        t_s = round(start / float(sample_rate), 3)
        if rms < silence_threshold_rms:
            silent_frames += 1
            if not in_silence:
                in_silence = True
                silence_start_s = t_s
        else:
            if in_silence:
                silence_intervals.append({"start_s": silence_start_s, "end_s": t_s})
                in_silence = False
    if in_silence:
        silence_intervals.append({"start_s": silence_start_s, "end_s": duration_s})

    avg_frame_rms = sum(frame_rms_list) / len(frame_rms_list) if frame_rms_list else 0.0
    var_rms = (
        sum((r - avg_frame_rms) ** 2 for r in frame_rms_list) / len(frame_rms_list)
        if frame_rms_list
        else 0.0
    )
    std_rms = math.sqrt(var_rms)

    return {
        "available": True,
        "duration_seconds": duration_s,
        "sample_rate_hz": sample_rate,
        "channels": channels,
        "sample_width_bits": sample_width * 8,
        "file_size_bytes": path.stat().st_size,
        "rms_energy": round(overall_rms, 5),
        "peak_amplitude": round(peak, 5),
        "rms_std_dev": round(std_rms, 5),
        "silence_ratio": round(silent_frames / len(frame_rms_list), 3) if frame_rms_list else 0.0,
        "silence_interval_count": len(silence_intervals),
        "silence_intervals_sample": silence_intervals[:10],
        "method": (
            f"Mono-downmixed PCM RMS computed in {frame_ms}ms windows; "
            f"silence threshold RMS < {silence_threshold_rms}."
        ),
        "limitations": (
            "Measures signal energy and pause timing only. "
            "Does NOT measure emotion, naturalness, pronunciation, or perceived quality."
        ),
    }

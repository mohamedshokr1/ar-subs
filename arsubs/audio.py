"""ffmpeg helpers: pull the audio out, split it when the file is long."""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path


class AudioError(RuntimeError):
    pass


def check_tools():
    for name in ("ffmpeg", "ffprobe"):
        if shutil.which(name) is None:
            raise AudioError(
                f"{name} not found. Install ffmpeg first (apt install ffmpeg / brew install ffmpeg)."
            )


def duration(path) -> float:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "json", str(path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise AudioError(f"ffprobe failed on {path}: {result.stderr.strip()[:200]}")
    try:
        return float(json.loads(result.stdout)["format"]["duration"])
    except (KeyError, ValueError):
        raise AudioError(f"could not read the duration of {path}")


def to_wav(source, target, sample_rate: int = 16000):
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(source),
        "-vn", "-ac", "1", "-ar", str(sample_rate),
        "-c:a", "pcm_s16le", str(target),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise AudioError(f"ffmpeg could not read {source}: {result.stderr.strip()[:300]}")


def split_wav(wav, folder, chunk_seconds: int):
    """Cut the wav into fixed chunks and return the part paths in order."""
    pattern = str(Path(folder) / "part%03d.wav")
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(wav),
        "-f", "segment", "-segment_time", str(chunk_seconds),
        "-reset_timestamps", "1", "-c:a", "pcm_s16le", pattern,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise AudioError(f"splitting failed: {result.stderr.strip()[:300]}")
    return sorted(str(p) for p in Path(folder).glob("part*.wav"))


def plan_offsets(parts):
    """Start time of every part, counted from the real durations ffmpeg wrote."""
    offsets, running = [], 0.0
    for part in parts:
        offsets.append(running)
        running += duration(part)
    return offsets


def prepare(source, chunk_seconds: int = 600, workdir=None):
    """Extract audio and split it. Returns (parts, offsets, tempdir)."""
    check_tools()
    tmp = tempfile.mkdtemp(prefix="arsubs-", dir=workdir)
    wav = str(Path(tmp) / "audio.wav")
    to_wav(source, wav)
    total = duration(wav)
    if chunk_seconds <= 0 or total <= chunk_seconds:
        return [wav], [0.0], tmp
    parts = split_wav(wav, tmp, chunk_seconds)
    if not parts:
        raise AudioError("splitting produced no files")
    return parts, plan_offsets(parts), tmp

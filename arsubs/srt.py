"""Turning timed segments into an SRT file."""

from dataclasses import dataclass


@dataclass
class Segment:
    start: float
    end: float
    text: str


def format_time(seconds: float) -> str:
    if seconds < 0:
        seconds = 0.0
    millis = int(round(seconds * 1000))
    hours, millis = divmod(millis, 3600 * 1000)
    minutes, millis = divmod(millis, 60 * 1000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def wrap(text: str, limit: int = 42) -> str:
    """Break one line into at most two lines near the middle."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    words = text.split(" ")
    lines, current = [], ""
    for word in words:
        candidate = word if not current else current + " " + word
        if len(candidate) <= limit or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    if len(lines) > 2:
        # keep it readable: two lines, second one carries the rest
        lines = [lines[0], " ".join(lines[1:])]
    return "\n".join(lines)


def merge_short(segments, min_duration: float = 0.8, max_gap: float = 0.4):
    """Glue very short fragments onto the next segment so the subtitle stays readable."""
    if not segments:
        return []
    merged = []
    pending = None
    for seg in segments:
        if pending is None:
            pending = Segment(seg.start, seg.end, seg.text)
            continue
        too_short = (pending.end - pending.start) < min_duration
        close = seg.start - pending.end <= max_gap
        if too_short and close:
            pending = Segment(pending.start, seg.end, pending.text + " " + seg.text)
        else:
            merged.append(pending)
            pending = Segment(seg.start, seg.end, seg.text)
    if pending is not None:
        merged.append(pending)
    return [Segment(s.start, s.end, " ".join(s.text.split())) for s in merged if s.text.strip()]


def build(segments, max_chars: int = 42) -> str:
    blocks = []
    index = 0
    for seg in segments:
        text = wrap(seg.text, max_chars)
        if not text:
            continue
        index += 1
        end = max(seg.end, seg.start + 0.2)
        blocks.append(f"{index}\n{format_time(seg.start)} --> {format_time(end)}\n{text}\n")
    return "\n".join(blocks)


def tidy(segments, min_duration: float = 0.5):
    """Keep cues in order and stop them from overlapping each other."""
    out = []
    for seg in segments:
        if out and seg.start < out[-1].end:
            start = out[-1].end
            end = max(seg.end, start + min_duration)
            out.append(Segment(start, end, seg.text))
        else:
            out.append(seg)
    return out

"""Grouping transcribed words into subtitle cues you can actually read."""

from .srt import Segment


def from_words(words, max_duration=7.0, max_chars=84, pause=0.7):
    """Cut a stream of timed words into cues: at a pause, at max length, at max duration."""
    cues = []
    current = []
    for word in words:
        if current:
            gap = word.start - current[-1].end
            length = len(" ".join(item.text for item in current + [word]))
            too_long = (word.end - current[0].start) > max_duration
            if gap > pause or too_long or length > max_chars:
                cues.append(_cue(current))
                current = []
        current.append(word)
    if current:
        cues.append(_cue(current))
    return [cue for cue in cues if cue.text.strip()]


def _cue(words):
    text = " ".join(word.text for word in words)
    return Segment(words[0].start, words[-1].end, " ".join(text.split()))


def from_segments(segments, max_duration=7.0):
    """Fallback for services that only give sentence timings."""
    out = []
    for segment in segments:
        text = " ".join(segment.text.split())
        if not text:
            continue
        span = max(segment.end - segment.start, 0.001)
        if span <= max_duration:
            out.append(Segment(segment.start, segment.end, text))
            continue
        # split the sentence evenly by word count so each cue stays readable
        words = text.split(" ")
        pieces = int(span // max_duration) + 1
        per_piece = max(1, len(words) // pieces)
        step = span / pieces
        for index in range(0, len(words), per_piece):
            part = words[index:index + per_piece]
            if not part:
                continue
            start = segment.start + (index / max(1, len(words))) * span
            out.append(Segment(start, min(segment.end, start + step), " ".join(part)))
    return out


def build(transcript, max_duration=7.0):
    if transcript.words:
        return from_words(transcript.words, max_duration=max_duration)
    return from_segments(transcript.segments, max_duration=max_duration)

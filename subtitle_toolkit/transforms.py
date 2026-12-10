"""Timing and text transforms: shift, two-point alignment, cleaning."""
from __future__ import annotations

import re

from .models import Track


def shift(track: Track, offset_ms: int) -> Track:
    """Move every cue by a fixed offset. Cues pushed before 0 are clamped to 0."""
    return Track([
        c.with_times(max(0, c.start + offset_ms), max(0, c.end + offset_ms)) for c in track
    ])


def align_two_points(
    track: Track, src_a: int, dst_a: int, src_b: int, dst_b: int
) -> Track:
    """Linearly re-time a track from two anchor points.

    Fixes both a constant offset and a frame-rate drift (e.g. 25 fps vs 23.976 fps):
    a cue at src_a moves to dst_a, a cue at src_b moves to dst_b, and everything
    in between is scaled proportionally.
    """
    if src_a == src_b:
        raise ValueError("anchor points must be at different source times")
    scale = (dst_b - dst_a) / (src_b - src_a)

    def remap(t: int) -> int:
        return max(0, round(dst_a + (t - src_a) * scale))

    return Track([c.with_times(remap(c.start), remap(c.end)) for c in track])


_TAGS = re.compile(r"<[^>]+>|\{\\[^}]*\}")        # HTML-style and ASS override tags
_SPACES = re.compile("[ \t\u3000]+")
_CJK = "\u3400-\u9fff\uf900-\ufaff"
_CJK_GAP = re.compile(rf"(?<=[{_CJK}]) (?=[{_CJK}])")  # stray space between Chinese chars


def clean_text(text: str, strip_tags: bool = True) -> str:
    if strip_tags:
        text = _TAGS.sub("", text)
    lines = [_SPACES.sub(" ", ln).strip() for ln in text.split("\n")]
    lines = [_CJK_GAP.sub("", ln) for ln in lines if ln]
    return "\n".join(lines)


def clean(track: Track, strip_tags: bool = True, min_gap_ms: int = 0) -> Track:
    """Clean text, drop empty cues, sort, and fix overlaps.

    If a cue overlaps the next one, its end is pulled back so that there is at
    least `min_gap_ms` between them (never shorter than its own start).
    """
    cues = [c.with_text(clean_text(c.text, strip_tags)) for c in track.sorted()]
    cues = [c for c in cues if c.text]
    for i in range(len(cues) - 1):
        cur, nxt = cues[i], cues[i + 1]
        limit = nxt.start - min_gap_ms
        if cur.end > limit:
            cues[i] = cur.with_times(cur.start, max(cur.start, limit))
    return Track(cues)

"""Read and write SRT and WebVTT subtitle files."""
from __future__ import annotations

import re
from pathlib import Path

from .models import Cue, Track, ms_to_parts

_TIME = r"(?:(\d+):)?(\d{1,2}):(\d{2})[,.](\d{1,3})"
_TIMING_LINE = re.compile(rf"^\s*{_TIME}\s*-->\s*{_TIME}")


class SubtitleParseError(ValueError):
    """Raised when a subtitle file cannot be parsed."""


def _to_ms(h: str | None, m: str, s: str, frac: str) -> int:
    frac_ms = int(frac.ljust(3, "0"))  # "5" -> 500 ms, "05" -> 50 ms
    return ((int(h or 0) * 60 + int(m)) * 60 + int(s)) * 1000 + frac_ms


def _parse_blocks(text: str, source: str) -> Track:
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    cues: list[Cue] = []
    for block_no, block in enumerate(re.split(r"\n\s*\n", text.strip()), start=1):
        lines = block.split("\n")
        idx = next((i for i, ln in enumerate(lines) if "-->" in ln), None)
        if idx is None:
            continue  # header, NOTE or STYLE block in VTT; numbering-only junk in SRT
        match = _TIMING_LINE.match(lines[idx])
        if not match:
            raise SubtitleParseError(f"{source}: bad timing line in block {block_no}: {lines[idx]!r}")
        g = match.groups()
        start, end = _to_ms(*g[:4]), _to_ms(*g[4:])
        body = "\n".join(lines[idx + 1 :]).strip()
        try:
            cues.append(Cue(start, end, body))
        except ValueError as exc:
            raise SubtitleParseError(f"{source}: block {block_no}: {exc}") from exc
    return Track(cues)


def parse_srt(text: str) -> Track:
    return _parse_blocks(text, "SRT")


def parse_vtt(text: str) -> Track:
    if not text.lstrip("\ufeff").startswith("WEBVTT"):
        raise SubtitleParseError("VTT: file must start with 'WEBVTT'")
    return _parse_blocks(text, "VTT")


def _fmt(ms: int, sep: str) -> str:
    h, m, s, ms = ms_to_parts(ms)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def to_srt(track: Track) -> str:
    out = [
        f"{i}\n{_fmt(c.start, ',')} --> {_fmt(c.end, ',')}\n{c.text}\n"
        for i, c in enumerate(track, start=1)
    ]
    return "\n".join(out)


def to_vtt(track: Track) -> str:
    out = ["WEBVTT\n"]
    out += [f"{_fmt(c.start, '.')} --> {_fmt(c.end, '.')}\n{c.text}\n" for c in track]
    return "\n".join(out)


READERS = {".srt": parse_srt, ".vtt": parse_vtt}
WRITERS = {".srt": to_srt, ".vtt": to_vtt}


def load(path: str | Path) -> Track:
    path = Path(path)
    reader = READERS.get(path.suffix.lower())
    if reader is None:
        raise SubtitleParseError(f"unsupported input format: {path.suffix}")
    return reader(path.read_text(encoding="utf-8-sig"))


def save(track: Track, path: str | Path) -> None:
    path = Path(path)
    writer = WRITERS.get(path.suffix.lower())
    if writer is None:
        raise SubtitleParseError(f"unsupported output format: {path.suffix}")
    path.write_text(writer(track), encoding="utf-8")

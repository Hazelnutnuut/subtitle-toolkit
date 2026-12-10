"""Localization QA checks for subtitle tracks.

Default limits follow common Chinese subtitling practice (and are easy to
change per client style guide): max 16 full-width characters per line,
2 lines per cue, a reading speed of max 9 characters per second, and a
minimum on-screen time of 1 second.
"""
from __future__ import annotations

import unicodedata
from collections import Counter
from dataclasses import dataclass, field

from .models import Track
from .transforms import _TAGS


@dataclass(frozen=True)
class StyleGuide:
    max_line_width: float = 16      # in full-width character units
    max_lines: int = 2
    max_cps: float = 9.0            # characters per second
    min_duration_ms: int = 1000
    max_duration_ms: int = 7000
    min_gap_ms: int = 80


@dataclass(frozen=True)
class Issue:
    cue_no: int          # 1-based, as shown in the SRT file
    check: str
    detail: str


@dataclass
class Report:
    total_cues: int
    issues: list[Issue] = field(default_factory=list)

    @property
    def cues_with_issues(self) -> int:
        return len({i.cue_no for i in self.issues})

    @property
    def pass_rate(self) -> float:
        if self.total_cues == 0:
            return 1.0
        return 1 - self.cues_with_issues / self.total_cues

    def counts(self) -> Counter:
        return Counter(i.check for i in self.issues)


def display_width(text: str) -> float:
    """Full-width chars (Chinese, full-width punctuation) count 1, half-width count 0.5."""
    return sum(1 if unicodedata.east_asian_width(ch) in "WF" else 0.5 for ch in text)


def reading_chars(text: str) -> int:
    """Characters a viewer has to read: letters, digits and CJK, ignoring spaces/punctuation."""
    return sum(1 for ch in text if ch.isalnum())


def check(track: Track, guide: StyleGuide = StyleGuide()) -> Report:
    report = Report(total_cues=len(track))
    add = report.issues.append
    cues = list(track)
    for n, c in enumerate(cues, start=1):
        visible = _TAGS.sub("", c.text)  # formatting tags are not shown on screen
        lines = visible.split("\n")
        if len(lines) > guide.max_lines:
            add(Issue(n, "too_many_lines", f"{len(lines)} lines > {guide.max_lines}"))
        for ln in lines:
            w = display_width(ln)
            if w > guide.max_line_width:
                add(Issue(n, "line_too_long", f"width {w:g} > {guide.max_line_width:g}: {ln!r}"))
        if c.duration < guide.min_duration_ms:
            add(Issue(n, "too_short", f"{c.duration} ms < {guide.min_duration_ms} ms"))
        if c.duration > guide.max_duration_ms:
            add(Issue(n, "too_long", f"{c.duration} ms > {guide.max_duration_ms} ms"))
        if c.duration > 0:
            cps = reading_chars(visible) / (c.duration / 1000)
            if cps > guide.max_cps:
                add(Issue(n, "reading_speed", f"{cps:.1f} cps > {guide.max_cps:g}"))
        if n < len(cues):
            gap = cues[n].start - c.end
            if gap < 0:
                add(Issue(n, "overlap", f"overlaps next cue by {-gap} ms"))
            elif gap < guide.min_gap_ms:
                add(Issue(n, "gap_too_small", f"{gap} ms < {guide.min_gap_ms} ms"))
    return report


def format_report(report: Report) -> str:
    lines = [
        f"Cues checked: {report.total_cues}",
        f"Cues with issues: {report.cues_with_issues}",
        f"Pass rate: {report.pass_rate:.1%}",
    ]
    if report.issues:
        lines.append("\nBy check:")
        lines += [f"  {name}: {count}" for name, count in report.counts().most_common()]
        lines.append("\nDetails:")
        lines += [f"  #{i.cue_no} [{i.check}] {i.detail}" for i in report.issues]
    return "\n".join(lines)

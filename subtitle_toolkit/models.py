"""Core data model: a subtitle cue and a subtitle track."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Iterator


@dataclass(frozen=True)
class Cue:
    """One subtitle cue. Times are integer milliseconds."""

    start: int
    end: int
    text: str

    def __post_init__(self) -> None:
        if self.start < 0:
            raise ValueError(f"start must be >= 0, got {self.start}")
        if self.end < self.start:
            raise ValueError(f"end ({self.end}) is before start ({self.start})")

    @property
    def duration(self) -> int:
        return self.end - self.start

    def with_times(self, start: int, end: int) -> "Cue":
        return replace(self, start=start, end=end)

    def with_text(self, text: str) -> "Cue":
        return replace(self, text=text)


@dataclass
class Track:
    """An ordered list of cues."""

    cues: list[Cue] = field(default_factory=list)

    def __iter__(self) -> Iterator[Cue]:
        return iter(self.cues)

    def __len__(self) -> int:
        return len(self.cues)

    def __getitem__(self, i: int) -> Cue:
        return self.cues[i]

    def sorted(self) -> "Track":
        return Track(sorted(self.cues, key=lambda c: (c.start, c.end)))


def ms_to_parts(ms: int) -> tuple[int, int, int, int]:
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return h, m, s, ms

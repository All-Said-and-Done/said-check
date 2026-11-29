"""Parse SRT and WebVTT caption files into a common list of cues."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

_TIME = re.compile(
    r"(?:(?P<h>\d+):)?(?P<m>\d{1,2}):(?P<s>\d{1,2})[.,](?P<ms>\d{1,3})"
)
_ARROW = re.compile(r"^\s*(?P<start>\S+)\s+-->\s+(?P<end>\S+)")
_TAG = re.compile(r"<[^>]+>|\{\\[^}]*\}")


@dataclass
class Word:
    """A word with an optional ASR confidence score (0..1)."""

    text: str
    confidence: float | None = None


@dataclass
class Cue:
    index: int
    start: float  # seconds
    end: float  # seconds
    lines: list[str]
    words: list[Word] = field(default_factory=list)  # filled from JSON input only

    @property
    def duration(self) -> float:
        return self.end - self.start

    @property
    def text(self) -> str:
        return " ".join(self.lines)


def parse_timestamp(value: str) -> float:
    m = _TIME.fullmatch(value.strip())
    if not m:
        raise ValueError(f"bad timestamp: {value!r}")
    h = int(m["h"] or 0)
    ms = int(m["ms"].ljust(3, "0"))
    return h * 3600 + int(m["m"]) * 60 + int(m["s"]) + ms / 1000


def format_timestamp(seconds: float) -> str:
    total_ms = round(seconds * 1000)
    h, rem = divmod(total_ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02}:{m:02}:{s:02}.{ms:03}"


def strip_markup(line: str) -> str:
    return _TAG.sub("", line).strip()


def parse_text(text: str) -> list[Cue]:
    """Parse SRT or VTT text. Header, NOTE and STYLE blocks are skipped."""
    text = text.lstrip("﻿").replace("\r\n", "\n").replace("\r", "\n")
    cues: list[Cue] = []
    for block in re.split(r"\n\s*\n", text):
        lines = [ln for ln in block.split("\n") if ln.strip()]
        timing_at = next((i for i, ln in enumerate(lines) if _ARROW.match(ln)), None)
        if timing_at is None:
            continue  # WEBVTT header, NOTE, STYLE, REGION, or junk
        m = _ARROW.match(lines[timing_at])
        assert m
        body = [strip_markup(ln) for ln in lines[timing_at + 1 :]]
        cues.append(
            Cue(
                index=len(cues) + 1,
                start=parse_timestamp(m["start"]),
                end=parse_timestamp(m["end"]),
                lines=[ln for ln in body if ln],
            )
        )
    return cues


def load(path: str | Path) -> list[Cue]:
    return parse_text(Path(path).read_text(encoding="utf-8-sig"))

"""Caption quality rules.

Default thresholds are common industry ranges, not a legal standard. Tune a
Profile to whichever guideline a customer requires (FCC, DCMP, a platform's
style guide) before claiming compliance with it.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .cues import Cue


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass(frozen=True)
class Profile:
    max_chars_per_line: int = 42
    max_lines: int = 2
    max_chars_per_second: float = 20.0
    min_duration: float = 0.833  # seconds (about 5/6 s)
    max_duration: float = 7.0
    min_gap: float = 0.083  # seconds between cues (about 2 frames at 24fps)
    low_confidence: float = 0.6  # flag words below this ASR confidence


@dataclass
class Issue:
    rule: str
    severity: Severity
    cue: int
    message: str


def check(cues: list[Cue], profile: Profile = Profile()) -> list[Issue]:
    issues: list[Issue] = []
    add = issues.append

    for i, cue in enumerate(cues):
        n = cue.index
        if cue.end <= cue.start:
            add(Issue("timing.non_positive", Severity.ERROR, n, "end time is not after start time"))
            continue
        if not cue.lines:
            add(Issue("text.empty", Severity.WARNING, n, "cue has no text"))

        if len(cue.lines) > profile.max_lines:
            add(Issue("layout.too_many_lines", Severity.ERROR, n,
                      f"{len(cue.lines)} lines (max {profile.max_lines})"))
        for line in cue.lines:
            if len(line) > profile.max_chars_per_line:
                add(Issue("layout.line_too_long", Severity.ERROR, n,
                          f"{len(line)} chars (max {profile.max_chars_per_line}): {line!r}"))

        chars = sum(len(ln) for ln in cue.lines)
        cps = chars / cue.duration
        if cps > profile.max_chars_per_second:
            add(Issue("reading.too_fast", Severity.ERROR, n,
                      f"{cps:.1f} chars/sec (max {profile.max_chars_per_second:g})"))

        if cue.duration < profile.min_duration:
            add(Issue("timing.too_short", Severity.WARNING, n,
                      f"on screen {cue.duration:.2f}s (min {profile.min_duration:g}s)"))
        if cue.duration > profile.max_duration:
            add(Issue("timing.too_long", Severity.WARNING, n,
                      f"on screen {cue.duration:.2f}s (max {profile.max_duration:g}s)"))

        if i + 1 < len(cues):
            nxt = cues[i + 1]
            gap = nxt.start - cue.end
            if gap < 0:
                add(Issue("timing.overlap", Severity.ERROR, n,
                          f"overlaps cue {nxt.index} by {-gap:.3f}s"))
            elif 0 < gap < profile.min_gap:
                add(Issue("timing.gap_too_small", Severity.INFO, n,
                          f"{gap:.3f}s gap before cue {nxt.index}; close it or widen it"))
            if nxt.start < cue.start:
                add(Issue("timing.out_of_order", Severity.ERROR, nxt.index,
                          f"starts before cue {n}"))

        low = [w.text for w in cue.words
               if w.confidence is not None and w.confidence < profile.low_confidence]
        if low:
            add(Issue("asr.low_confidence", Severity.WARNING, n,
                      "review: " + ", ".join(low)))

    return issues

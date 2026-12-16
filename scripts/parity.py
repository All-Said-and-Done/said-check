"""Check that web/said-check.js reports exactly what the Python checker reports.

    python scripts/parity.py [N]      # N random caption files (default 3000), needs node

Exits 1 and prints the first differences if any file disagrees.
"""

from __future__ import annotations

import json
import random
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from said_check import check, parse_text  # noqa: E402

WORDS = ["the", "council", "will", "now", "vote", "on", "item", "seven", "Pomona",
         "it's", 'say "yes"', "back\\slash", "café", "naïve", "über", "日本", "😀", "[music]",
         "<i>italic</i>", "{\\an8}", "<v Mayor>", "a" * 30, "Mr.", "O'Brien", "—"]


def stamp(t: float, vtt: bool, rng: random.Random) -> str:
    t = max(t, 0)
    ms = round(t * 1000)
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    sep = "." if vtt else ","
    frac = f"{ms:03}"
    if rng.random() < 0.1:
        frac = frac[: rng.choice([1, 2])]  # short fractions: "5" means 500 ms
    if vtt and h == 0 and rng.random() < 0.5:
        return f"{m:02}:{s:02}{sep}{frac}"
    return f"{h:02}:{m:02}:{s:02}{sep}{frac}"


def make(rng: random.Random) -> str:
    vtt = rng.random() < 0.5
    out = ["WEBVTT", "", "NOTE generated", ""] if vtt else []
    t = rng.uniform(0, 4000)
    for i in range(rng.randint(0, 25)):
        # durations around the thresholds, with exact ties like 4.0 and 0.25 on purpose
        dur = rng.choice([rng.uniform(-0.5, 9), rng.choice([0.25, 0.5, 0.833, 4, 7, 7.001]),
                          round(rng.uniform(0.1, 8), rng.choice([1, 2, 3]))])
        start = t
        end = t + dur
        lines = [" ".join(rng.choice(WORDS) for _ in range(rng.randint(0, 9)))
                 for _ in range(rng.choice([0, 1, 1, 2, 2, 3]))]
        if not vtt:
            out.append(str(i + 1))
        out.append(f"{stamp(start, vtt, rng)} --> {stamp(end, vtt, rng)}"
                   + (" align:start" if vtt and rng.random() < 0.2 else ""))
        out.extend(lines)
        out.append("")
        t = end + rng.choice([rng.uniform(-1, 1), 0, 0.04, 0.083, rng.uniform(0, 0.1)])
    text = ("\r\n" if rng.random() < 0.2 else "\n").join(out)
    if rng.random() < 0.1:
        text = "﻿" + text
    if rng.random() < 0.05:
        text = text.replace("-->", "--> bad:", 1)
    return text


def python_results(text: str):
    try:
        return [[i.rule, i.severity.value, i.cue, i.message] for i in check(parse_text(text))]
    except ValueError:
        return "parse-error"


def main() -> int:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    rng = random.Random(1234)
    texts = [make(rng) for _ in range(n)]
    proc = subprocess.run(["node", str(ROOT / "scripts" / "parity_runner.mjs")],
                          input=json.dumps(texts), capture_output=True, text=True,
                          encoding="utf-8", check=True)
    js = json.loads(proc.stdout)
    bad = [(t, p, j) for t, j in zip(texts, js) if (p := python_results(t)) != j]
    issues = sum(len(r) for r in js if isinstance(r, list))
    print(f"{n} files, {issues} issues compared, {len(bad)} files differ")
    for t, p, j in bad[:3]:
        print("---- file ----\n" + t[:800])
        print("python:", p)
        print("js:    ", j)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())

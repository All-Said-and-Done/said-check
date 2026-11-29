"""Command line: said-check FILE [FILE...]"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict

from . import __version__
from .cues import format_timestamp, load
from .rules import Profile, Severity, check

# TODO: point at the Said & Done service page once it exists.
UPGRADE = "Want all of this fixed for you? Said & Done can caption it properly."


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="said-check", description="Check SRT/VTT caption quality.")
    p.add_argument("files", nargs="+")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.add_argument("--max-cps", type=float, default=Profile.max_chars_per_second)
    p.add_argument("--max-line", type=int, default=Profile.max_chars_per_line)
    p.add_argument("--version", action="version", version=__version__)
    args = p.parse_args(argv)

    profile = Profile(max_chars_per_second=args.max_cps, max_chars_per_line=args.max_line)
    report = {}
    errors = 0
    for path in args.files:
        cues = load(path)
        issues = check(cues, profile)
        errors += sum(i.severity is Severity.ERROR for i in issues)
        report[path] = (cues, issues)

    if args.json:
        out = {path: [asdict(i) | {"severity": i.severity.value} for i in issues]
               for path, (_, issues) in report.items()}
        json.dump(out, sys.stdout, indent=2)
        print()
    else:
        for path, (cues, issues) in report.items():
            starts = {c.index: c.start for c in cues}
            print(f"{path}: {len(cues)} cues, {len(issues)} issues")
            for i in issues:
                ts = format_timestamp(starts.get(i.cue, 0))
                print(f"  [{i.severity.value:7}] #{i.cue} {ts}  {i.rule}: {i.message}")
        if errors:
            print(f"\n{UPGRADE}")

    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())

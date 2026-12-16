"""Command line: said-check FILE [FILE...]"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict

from . import __version__
from .cues import format_timestamp, load
from .rules import Profile, Severity, check

UPGRADE = "Want all of this fixed for you? Said and Done can caption it properly: https://allsaidanddone.org"

_GH_LEVEL = {Severity.ERROR: "error", Severity.WARNING: "warning", Severity.INFO: "notice"}


def _gh_data(value: str) -> str:
    """Escape a GitHub Actions workflow-command message."""
    return value.replace("%", "%25").replace(chr(13), "%0D").replace(chr(10), "%0A")


def _gh_prop(value: str) -> str:
    """Escape a GitHub Actions workflow-command property (file=, title=)."""
    return _gh_data(value).replace(":", "%3A").replace(",", "%2C")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="said-check", description="Check SRT/VTT caption quality.")
    p.add_argument("files", nargs="+")
    p.add_argument("--format", choices=["text", "json", "github"], default="text",
                   help="output style; 'github' prints GitHub Actions annotations")
    p.add_argument("--json", action="store_true", help="same as --format json")
    p.add_argument("--max-cps", type=float, default=Profile.max_chars_per_second)
    p.add_argument("--max-line", type=int, default=Profile.max_chars_per_line)
    p.add_argument("--version", action="version", version=__version__)
    args = p.parse_args(argv)
    # Captions can hold any language or emoji; Windows' default console encoding (cp1252) can't,
    # and printing them crashed. Always write UTF-8, like the npm version.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    profile = Profile(max_chars_per_second=args.max_cps, max_chars_per_line=args.max_line)
    report = {}
    errors = 0
    for path in args.files:
        cues = load(path)
        issues = check(cues, profile)
        errors += sum(i.severity is Severity.ERROR for i in issues)
        report[path] = (cues, issues)

    fmt = "json" if args.json else args.format
    if fmt == "json":
        out = {path: [asdict(i) | {"severity": i.severity.value} for i in issues]
               for path, (_, issues) in report.items()}
        json.dump(out, sys.stdout, indent=2)
        print()
    elif fmt == "github":
        for path, (cues, issues) in report.items():
            starts = {c.index: c.start for c in cues}
            for i in issues:
                ts = format_timestamp(starts.get(i.cue, 0))
                title = _gh_prop("said-check " + i.rule)
                msg = _gh_data(f"caption #{i.cue} at {ts}: {i.message}")
                print(f"::{_GH_LEVEL[i.severity]} file={_gh_prop(path)},title={title}::{msg}")
            print(f"{path}: {len(cues)} cues, {len(issues)} issues")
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

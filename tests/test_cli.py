import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from said_check.cli import main

ROOT = Path(__file__).resolve().parent.parent

BAD = """1
00:00:01,000 --> 00:00:03,000
Hello there.

2
00:00:02,500 --> 00:00:03,000
This line is far too long to read in the time it is on screen at all.
"""

GOOD = """WEBVTT

00:01.000 --> 00:03.000
Good evening, everyone.
"""


@pytest.fixture
def files(tmp_path):
    bad = tmp_path / "bad,file.srt"
    good = tmp_path / "good.vtt"
    bad.write_text(BAD, encoding="utf-8")
    good.write_text(GOOD, encoding="utf-8")
    return str(bad), str(good)


def test_exit_codes(files, capsys):
    bad, good = files
    assert main([good]) == 0
    assert main([bad]) == 1
    assert "allsaidanddone.org" in capsys.readouterr().out


def test_json_format(files, capsys):
    bad, _ = files
    main([bad, "--format", "json"])
    out = json.loads(capsys.readouterr().out)
    assert {i["rule"] for i in out[bad]} >= {"timing.overlap", "reading.too_fast"}
    main([bad, "--json"])
    assert json.loads(capsys.readouterr().out) == out


def test_github_annotations(files, capsys):
    bad, good = files
    assert main([bad, good, "--format", "github"]) == 1
    lines = capsys.readouterr().out.splitlines()
    ann = [ln for ln in lines if ln.startswith("::")]
    assert ann and all(ln.startswith(("::error ", "::warning ", "::notice ")) for ln in ann)
    # the comma and colon in the path are escaped so GitHub reads the file property right
    assert all("bad%2Cfile.srt" in ln for ln in ann)
    assert any("title=said-check reading.too_fast::caption #2 at 00:00:02.500:" in ln for ln in ann)
    assert "allsaidanddone.org" not in "\n".join(lines)


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_browser_version_matches_python():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "parity.py"), "600"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr

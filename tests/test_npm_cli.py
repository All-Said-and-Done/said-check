"""The npm command line (bin/said-check.mjs) must print exactly what the Python one prints."""

import json
import random
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from said_check import parse_text  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def run(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout


def both(args, cwd):
    py = run([sys.executable, "-m", "said_check.cli", *args], cwd)
    js = run(["node", str(ROOT / "bin" / "said-check.mjs"), *args], cwd)
    return py, js


@pytest.fixture(scope="module")
def files(tmp_path_factory):
    from parity import make  # the same random caption generator the browser parity check uses

    d = tmp_path_factory.mktemp("captions")
    rng = random.Random(99)
    out = []
    while len(out) < 40:
        text = make(rng)
        try:
            parse_text(text)
        except ValueError:
            continue  # malformed timestamps: the two CLIs report those differently on purpose
        p = d / f"c{len(out):02d},x.{'vtt' if text.startswith(('WEBVTT', chr(0xFEFF) + 'WEBVTT')) else 'srt'}"
        p.write_text(text, encoding="utf-8", newline="")
        out.append(p.name)
    return d, out


@pytest.mark.parametrize("fmt", [[], ["--format", "json"], ["--json"], ["--format", "github"],
                                 ["--max-cps", "17.5", "--max-line", "32"]])
def test_same_output_and_exit_code(files, fmt):
    d, names = files
    for chunk in (names[:1], names[1:5], names[5:]):
        py, js = both([*chunk, *fmt], d)
        assert js == py


def test_version_matches_python_package():
    from said_check import __version__

    pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    assert pkg["version"] == __version__
    assert run(["node", str(ROOT / "bin" / "said-check.mjs"), "--version"], ROOT)[1].strip() == __version__


def test_usage_errors_exit_2(tmp_path):
    code, _ = run(["node", str(ROOT / "bin" / "said-check.mjs")], tmp_path)
    assert code == 2
    code, _ = run(["node", str(ROOT / "bin" / "said-check.mjs"), "--format", "xml", "a.srt"], tmp_path)
    assert code == 2
    code, _ = run(["node", str(ROOT / "bin" / "said-check.mjs"), "missing.srt"], tmp_path)
    assert code == 2

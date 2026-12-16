// said-check for the browser: a line-for-line port of src/said_check/cues.py and rules.py.
// Messages must match the Python output exactly; scripts/parity.py checks that.
// Runs entirely client-side: caption files never leave the user's machine.

export const DEFAULT_PROFILE = Object.freeze({
  max_chars_per_line: 42,
  max_lines: 2,
  max_chars_per_second: 20.0,
  min_duration: 0.833,
  max_duration: 7.0,
  min_gap: 0.083,
  low_confidence: 0.6,
});

const TIME = /^(?:(\d+):)?(\d{1,2}):(\d{1,2})[.,](\d{1,3})$/;
const ARROW = /^\s*(\S+)\s+-->\s+(\S+)/;
const TAG = /<[^>]+>|\{\\[^}]*\}/g;

// Python's str.strip() / len() work on code points; JS strings are UTF-16.
const pyStrip = (s) => s.replace(/^[\s\x1c-\x1f\x85]+|[\s\x1c-\x1f\x85]+$/g, "");
const pyLen = (s) => [...s].length;

export function parseTimestamp(value) {
  const m = TIME.exec(pyStrip(value));
  if (!m) throw new Error(`bad timestamp: ${pyRepr(value)}`);
  const h = parseInt(m[1] || "0", 10);
  const ms = parseInt(m[4].padEnd(3, "0"), 10);
  return h * 3600 + parseInt(m[2], 10) * 60 + parseInt(m[3], 10) + ms / 1000;
}

export function formatTimestamp(seconds) {
  const total = Math.round(seconds * 1000);
  const h = Math.floor(total / 3600000);
  const m = Math.floor((total % 3600000) / 60000);
  const s = Math.floor((total % 60000) / 1000);
  const ms = total % 1000;
  const p = (n, w) => String(n).padStart(w, "0");
  return `${p(h, 2)}:${p(m, 2)}:${p(s, 2)}.${p(ms, 3)}`;
}

const stripMarkup = (line) => pyStrip(line.replace(TAG, ""));

/** Parse SRT or VTT text. Header, NOTE and STYLE blocks are skipped. */
export function parseText(text) {
  text = text.replace(/^﻿+/, "").replace(/\r\n/g, "\n").replace(/\r/g, "\n");
  const cues = [];
  for (const block of text.split(/\n\s*\n/)) {
    const lines = block.split("\n").filter((ln) => pyStrip(ln));
    const at = lines.findIndex((ln) => ARROW.test(ln));
    if (at < 0) continue;
    const m = ARROW.exec(lines[at]);
    const body = lines.slice(at + 1).map(stripMarkup);
    cues.push({
      index: cues.length + 1,
      start: parseTimestamp(m[1]),
      end: parseTimestamp(m[2]),
      lines: body.filter((ln) => ln),
      words: [],
    });
  }
  return cues;
}

// Python's repr() of a str, for messages that quote a line.
function pyRepr(s) {
  const q = s.includes("'") && !s.includes('"') ? '"' : "'";
  let out = "";
  for (const ch of s) {
    const c = ch.codePointAt(0);
    if (ch === "\\") out += "\\\\";
    else if (ch === q) out += "\\" + q;
    else if (ch === "\n") out += "\\n";
    else if (ch === "\t") out += "\\t";
    else if (ch === "\r") out += "\\r";
    else if (c < 0x20 || c === 0x7f) out += "\\x" + c.toString(16).padStart(2, "0");
    else out += ch;
  }
  return q + out + q;
}

// Python's f"{x:.Nf}": exact binary value, ties to even (JS toFixed rounds ties up).
function pyFixed(x, n) {
  const scaled = x * 10 ** n;
  const floor = Math.floor(scaled);
  if (scaled - floor === 0.5 && Number.isInteger(x * 2 * 10 ** n)) {
    const even = floor % 2 === 0 ? floor : floor + 1;
    return (even / 10 ** n).toFixed(n);
  }
  return x.toFixed(n);
}

// Python's f"{x:g}" for the profile values used here.
function pyG(x) {
  if (Number.isInteger(x)) return String(x);
  return String(parseFloat(x.toPrecision(6)));
}

export function check(cues, profile = DEFAULT_PROFILE) {
  const p = { ...DEFAULT_PROFILE, ...profile };
  const issues = [];
  const add = (rule, severity, cue, message) => issues.push({ rule, severity, cue, message });

  cues.forEach((cue, i) => {
    const n = cue.index;
    const duration = cue.end - cue.start;
    if (cue.end <= cue.start) {
      add("timing.non_positive", "error", n, "end time is not after start time");
      return;
    }
    if (!cue.lines.length) add("text.empty", "warning", n, "cue has no text");

    if (cue.lines.length > p.max_lines)
      add("layout.too_many_lines", "error", n, `${cue.lines.length} lines (max ${p.max_lines})`);
    for (const line of cue.lines) {
      if (pyLen(line) > p.max_chars_per_line)
        add("layout.line_too_long", "error", n,
          `${pyLen(line)} chars (max ${p.max_chars_per_line}): ${pyRepr(line)}`);
    }

    const chars = cue.lines.reduce((a, ln) => a + pyLen(ln), 0);
    const cps = chars / duration;
    if (cps > p.max_chars_per_second)
      add("reading.too_fast", "error", n,
        `${pyFixed(cps, 1)} chars/sec (max ${pyG(p.max_chars_per_second)})`);

    if (duration < p.min_duration)
      add("timing.too_short", "warning", n,
        `on screen ${pyFixed(duration, 2)}s (min ${pyG(p.min_duration)}s)`);
    if (duration > p.max_duration)
      add("timing.too_long", "warning", n,
        `on screen ${pyFixed(duration, 2)}s (max ${pyG(p.max_duration)}s)`);

    if (i + 1 < cues.length) {
      const nxt = cues[i + 1];
      const gap = nxt.start - cue.end;
      if (gap < 0)
        add("timing.overlap", "error", n, `overlaps cue ${nxt.index} by ${pyFixed(-gap, 3)}s`);
      else if (gap > 0 && gap < p.min_gap)
        add("timing.gap_too_small", "info", n,
          `${pyFixed(gap, 3)}s gap before cue ${nxt.index}; close it or widen it`);
      if (nxt.start < cue.start)
        add("timing.out_of_order", "error", nxt.index, `starts before cue ${n}`);
    }

    const low = (cue.words || [])
      .filter((w) => w.confidence != null && w.confidence < p.low_confidence)
      .map((w) => w.text);
    if (low.length) add("asr.low_confidence", "warning", n, "review: " + low.join(", "));
  });
  return issues;
}

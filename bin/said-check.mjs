#!/usr/bin/env node
// said-check FILE [FILE...]: the same command line as the Python package, same output.
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { DEFAULT_PROFILE, check, formatTimestamp, parseText } from "../web/said-check.js";

const VERSION = createRequire(import.meta.url)("../package.json").version;
const UPGRADE = "Want all of this fixed for you? Said and Done can caption it properly: https://allsaidanddone.org";
const GH_LEVEL = { error: "error", warning: "warning", info: "notice" };
const USAGE = "usage: said-check [-h] [--format {text,json,github}] [--json] [--max-cps MAX_CPS] [--max-line MAX_LINE] [--version] files [files ...]";

const ghData = (v) => v.replace(/%/g, "%25").replace(/\r/g, "%0D").replace(/\n/g, "%0A");
const ghProp = (v) => ghData(v).replace(/:/g, "%3A").replace(/,/g, "%2C");
// Python's json.dump escapes every non-ASCII character; match it so both CLIs print the same bytes.
const asciiJson = (obj) => JSON.stringify(obj, null, 2).replace(/[\u007f-￿]/g, (c) => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0"));

function fail(msg) {
  process.stderr.write(`${USAGE}\nsaid-check: error: ${msg}\n`);
  process.exit(2);
}

function parseArgs(argv) {
  const opts = { format: "text", json: false, maxCps: DEFAULT_PROFILE.max_chars_per_second, maxLine: DEFAULT_PROFILE.max_chars_per_line, files: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    const value = () => {
      if (a.includes("=")) return a.slice(a.indexOf("=") + 1);
      if (i + 1 >= argv.length) fail(`argument ${a.split("=")[0]}: expected one argument`);
      return argv[++i];
    };
    const name = a.split("=")[0];
    if (a === "-h" || a === "--help") {
      process.stdout.write(`${USAGE}\n\nCheck SRT/VTT caption quality.\n\noptions:\n  --format {text,json,github}  output style; 'github' prints GitHub Actions annotations\n  --json                same as --format json\n  --max-cps MAX_CPS\n  --max-line MAX_LINE\n  --version             show program's version number and exit\n`);
      process.exit(0);
    } else if (a === "--version") {
      process.stdout.write(VERSION + "\n");
      process.exit(0);
    } else if (a === "--json") opts.json = true;
    else if (name === "--format") {
      const v = value();
      if (!["text", "json", "github"].includes(v)) fail(`argument --format: invalid choice: '${v}' (choose from 'text', 'json', 'github')`);
      opts.format = v;
    } else if (name === "--max-cps") {
      const v = Number(value());
      if (!Number.isFinite(v)) fail("argument --max-cps: invalid float value");
      opts.maxCps = v;
    } else if (name === "--max-line") {
      const v = value();
      if (!/^[+-]?\d+$/.test(v.trim())) fail(`argument --max-line: invalid int value: '${v}'`);
      opts.maxLine = parseInt(v, 10);
    } else if (a.startsWith("-") && a !== "-") fail(`unrecognized arguments: ${a}`);
    else opts.files.push(a);
  }
  if (!opts.files.length) fail("the following arguments are required: files");
  return opts;
}

function main() {
  const opts = parseArgs(process.argv.slice(2));
  const profile = { ...DEFAULT_PROFILE, max_chars_per_second: opts.maxCps, max_chars_per_line: opts.maxLine };
  const report = [];
  let errors = 0;
  for (const path of opts.files) {
    let cues;
    try {
      cues = parseText(readFileSync(path, "utf8"));
    } catch (e) {
      process.stderr.write(`said-check: ${path}: ${e.code === "ENOENT" ? "no such file" : e.message}\n`);
      process.exit(2);
    }
    const issues = check(cues, profile);
    errors += issues.filter((i) => i.severity === "error").length;
    report.push([path, cues, issues]);
  }

  const fmt = opts.json ? "json" : opts.format;
  const out = [];
  if (fmt === "json") {
    out.push(asciiJson(Object.fromEntries(report.map(([path, , issues]) => [path, issues]))));
  } else if (fmt === "github") {
    for (const [path, cues, issues] of report) {
      const starts = new Map(cues.map((c) => [c.index, c.start]));
      for (const i of issues) {
        const ts = formatTimestamp(starts.get(i.cue) ?? 0);
        out.push(`::${GH_LEVEL[i.severity]} file=${ghProp(path)},title=${ghProp("said-check " + i.rule)}::${ghData(`caption #${i.cue} at ${ts}: ${i.message}`)}`);
      }
      out.push(`${path}: ${cues.length} cues, ${issues.length} issues`);
    }
  } else {
    for (const [path, cues, issues] of report) {
      const starts = new Map(cues.map((c) => [c.index, c.start]));
      out.push(`${path}: ${cues.length} cues, ${issues.length} issues`);
      for (const i of issues) {
        const ts = formatTimestamp(starts.get(i.cue) ?? 0);
        out.push(`  [${i.severity.padEnd(7)}] #${i.cue} ${ts}  ${i.rule}: ${i.message}`);
      }
    }
    if (errors) out.push("", UPGRADE);
  }
  process.stdout.write(out.join("\n") + "\n");
  process.exitCode = errors ? 1 : 0;
}

main();

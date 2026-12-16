// Reads a JSON list of caption texts on stdin, prints the JS checker's results as JSON.
import { readFileSync } from "node:fs";
import { check, parseText } from "../web/said-check.js";

const texts = JSON.parse(readFileSync(0, "utf8"));
const out = texts.map((t) => {
  try {
    return check(parseText(t)).map(({ rule, severity, cue, message }) => [rule, severity, cue, message]);
  } catch (e) {
    return "parse-error";
  }
});
process.stdout.write(JSON.stringify(out));

# said-check

A free, open-source checker for caption files (SRT and WebVTT). Point it at a file and it flags problems that make captions hard to read or out of sync:

- Lines that are too long, or cues with too many lines
- Captions that are too fast to read (characters per second)
- Cues that are on screen too briefly or too long
- Overlapping, out-of-order, or nearly-touching cues
- Words the speech-to-text model was unsure about (when word confidence is available)

Try it in the browser, no install: **https://allsaidanddone.org/check/** (your file is never uploaded).

## Command line

```
pip install said-check
said-check meeting.srt
said-check --json captions/*.vtt
```

Exit code is `1` if any errors are found, so it works in CI. `--format github` prints GitHub Actions annotations.

## Node.js / npm

Same checks and the same output, no dependencies:

```
npx said-check meeting.srt
npx said-check --format json captions/*.vtt
```

Works with any package manager that uses the npm registry:

| | Add to a project | Run without installing |
|---|---|---|
| npm | `npm install said-check` | `npx said-check meeting.srt` |
| pnpm | `pnpm add said-check` | `pnpm dlx said-check meeting.srt` |
| Yarn | `yarn add said-check` | `yarn dlx said-check meeting.srt` |
| Bun | `bun add said-check` | `bunx said-check meeting.srt` |

Yarn 4 holds back newly published versions for a few days as a supply-chain safeguard ("quarantined"); use the previous version or another package manager in the meantime.

```js
import { check, parseText } from "said-check";

const issues = check(parseText(srtOrVttText), { max_chars_per_line: 32 });
for (const i of issues) console.log(i.cue, i.rule, i.message);
```

Works in Node 18+ and in the browser (it's what powers [the web checker](https://allsaidanddone.org/check/)). TypeScript types included. `tests/test_npm_cli.py` and `scripts/parity.py` check that the npm and Python versions report exactly the same thing.

## GitHub Action

Check every caption file in a repository on each push or pull request. Problems show up as annotations on the files.

```yaml
# .github/workflows/captions.yml
name: captions
on: [push, pull_request]
jobs:
  said-check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: All-Said-and-Done/said-check@v0.3.0
        with:
          files: "**/*.srt **/*.vtt"   # default
          # max-cps: "20"
          # max-line: "42"
          # fail-on-error: "true"
```

## pre-commit

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/All-Said-and-Done/said-check
    rev: v0.3.0
    hooks:
      - id: said-check
```

## Python

```python
from said_check import check, load

for issue in check(load("meeting.srt")):
    print(issue.cue, issue.rule, issue.message)
```

## Thresholds

Defaults are common industry ranges (42 characters per line, 2 lines, 20 characters per second, 0.83–7 seconds on screen). They are **not** a legal standard. Adjust the `Profile` to the guideline you are targeting.

## Roadmap

- [ ] WCAG / captioning-guideline checks (speaker identification, sound tags like `[music]`)
- [ ] JSON input with word-level confidence scores
- [ ] Auto-fix for safe issues (gap snapping, line re-breaking)
- [x] GitHub Action, pre-commit hook, browser version (`web/said-check.js`, kept identical to the Python by `scripts/parity.py`)
- [ ] Plugins for Subtitle Edit and OBS
- [ ] MCP server so AI agents can check captions

## License

Apache-2.0

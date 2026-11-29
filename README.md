# ensync-check

A free, open-source checker for caption files (SRT and WebVTT). Point it at a file and it flags problems that make captions hard to read or out of sync:

- Lines that are too long, or cues with too many lines
- Captions that are too fast to read (characters per second)
- Cues that are on screen too briefly or too long
- Overlapping, out-of-order, or nearly-touching cues
- Words the speech-to-text model was unsure about (when word confidence is available)

```
pip install -e .
ensync-check meeting.srt
ensync-check --json captions/*.vtt
```

Exit code is `1` if any errors are found, so it works in CI.

## Thresholds

Defaults are common industry ranges (42 characters per line, 2 lines, 20 characters per second, 0.83–7 seconds on screen). They are **not** a legal standard. Adjust the `Profile` to the guideline you are targeting.

## Roadmap

- [ ] WCAG / captioning-guideline checks (speaker identification, sound tags like `[music]`)
- [ ] JSON input with word-level confidence scores
- [ ] Auto-fix for safe issues (gap snapping, line re-breaking)
- [ ] Plugins for Subtitle Edit and OBS

## License

Apache-2.0

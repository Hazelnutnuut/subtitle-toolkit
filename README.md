# subtitle-toolkit

![tests](https://github.com/Hazelnutnuut/subtitle-toolkit/actions/workflows/ci.yml/badge.svg)

A small, dependency-free Python toolkit for the repetitive parts of subtitle localization:
format conversion, re-timing, text cleanup and style-guide QA.

I built it to replace manual timestamp alignment and subtitle-format conversion in a
Mandarin speech-corpus project, where annotators were spending most of their time fixing
timing by hand rather than checking language.

## What it does

| Command | What it solves |
|---|---|
| `subtk convert` | SRT ↔ WebVTT conversion (handles BOM, CRLF, short VTT timestamps, NOTE blocks) |
| `subtk shift` | Moves every cue by a fixed offset |
| `subtk align` | **Two-point linear re-timing**: fixes a constant offset *and* frame-rate drift (e.g. 25 → 23.976 fps) from two anchor cues |
| `subtk clean` | Strips HTML/ASS tags, removes stray spaces between Chinese characters, drops empty cues, sorts, fixes overlaps |
| `subtk qa` | Checks a track against a subtitle style guide and reports a pass rate |

### QA checks

Defaults follow common Chinese subtitling practice and can be changed per client style guide:

| Check | Default |
|---|---|
| Line width (full-width characters; Latin counts as half) | ≤ 16 |
| Lines per cue | ≤ 2 |
| Reading speed (characters per second, punctuation ignored) | ≤ 9 cps |
| Cue duration | 1 s – 7 s |
| Gap between cues | ≥ 80 ms, no overlaps |

## Install

```bash
git clone https://github.com/Hazelnutnuut/subtitle-toolkit.git
cd subtitle-toolkit
pip install -e .
```

Python 3.9+, no third-party dependencies.

## Usage

```bash
# Convert
subtk convert episode01.srt episode01.vtt

# Subtitles are 2.5 s late
subtk shift episode01.srt fixed.srt --by -0:02.5

# Subtitles drift: the cue at 0:10 should be at 0:12, the cue at 1:40 should be at 1:46
subtk align episode01.srt fixed.srt --src-a 0:10 --dst-a 0:12 --src-b 1:40 --dst-b 1:46

# Clean up translator output
subtk clean raw.srt clean.srt --min-gap 80

# QA report (exit code 1 if any issue, so it can gate a CI or delivery step)
subtk qa clean.srt
subtk qa clean.srt --json > report.json
```

Example QA output on [`examples/sample_zh.srt`](examples/sample_zh.srt):

```
Cues checked: 5
Cues with issues: 5
Pass rate: 0.0%

By check:
  too_short: 2
  line_too_long: 2
  overlap: 1
  reading_speed: 1
```

### As a library

```python
from subtitle_toolkit import load, clean, check, save

track = clean(load("raw.srt"))
report = check(track)
print(f"{report.pass_rate:.0%} of cues pass")
save(track, "clean.vtt")
```

## Design notes

- **Times are integer milliseconds** everywhere, so repeated conversions never accumulate float rounding errors.
- **`Cue` is immutable**; every transform returns a new `Track`, which makes transforms easy to chain and test.
- **Width is measured, not counted**: `unicodedata.east_asian_width` tells full-width Chinese characters
  apart from half-width Latin ones, so mixed lines like `请重启 AWS 服务器` are measured correctly.
- **The QA exit code** (0 = clean, 1 = issues, 2 = unreadable file) lets the check run as a gate in a
  delivery pipeline.

## Tests

```bash
python -m unittest discover -s tests -t . -v
```

GitHub Actions runs the test suite on Python 3.11, 3.12 and 3.13 on every push.

## Roadmap

- ASS/SSA support
- Automatic alignment against an ASR transcript instead of manual anchors
- LLM-assisted line breaking that respects Chinese phrase boundaries

## License

MIT

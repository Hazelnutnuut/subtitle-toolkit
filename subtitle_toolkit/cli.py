"""Command-line interface: `subtk convert | shift | align | clean | qa`."""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict

from . import formats, qa, transforms


def _time(value: str) -> int:
    """Accept '00:01:02,500', '1:02.5' or plain milliseconds."""
    if value.lstrip("-").isdigit():
        return int(value)
    sign = -1 if value.startswith("-") else 1
    parts = value.lstrip("-").replace(",", ".").split(":")
    seconds = sum(float(p) * 60 ** i for i, p in enumerate(reversed(parts)))
    return sign * round(seconds * 1000)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="subtk", description="Subtitle localization toolkit")
    sub = p.add_subparsers(dest="command", required=True)

    c = sub.add_parser("convert", help="convert between SRT and VTT")
    c.add_argument("input"); c.add_argument("output")

    s = sub.add_parser("shift", help="shift all cues by an offset")
    s.add_argument("input"); s.add_argument("output")
    s.add_argument("--by", type=_time, required=True, help="e.g. 1500, -0:02.5")

    a = sub.add_parser("align", help="two-point linear re-timing (offset + drift)")
    a.add_argument("input"); a.add_argument("output")
    for name in ("src-a", "dst-a", "src-b", "dst-b"):
        a.add_argument(f"--{name}", type=_time, required=True)

    cl = sub.add_parser("clean", help="strip tags, fix spacing, remove empties, fix overlaps")
    cl.add_argument("input"); cl.add_argument("output")
    cl.add_argument("--keep-tags", action="store_true")
    cl.add_argument("--min-gap", type=int, default=80, help="ms between cues (default 80)")

    q = sub.add_parser("qa", help="check a track against a subtitle style guide")
    q.add_argument("input")
    q.add_argument("--max-line-width", type=float, default=16)
    q.add_argument("--max-cps", type=float, default=9.0)
    q.add_argument("--json", action="store_true", help="machine-readable output")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        track = formats.load(args.input)
    except (OSError, formats.SubtitleParseError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.command == "qa":
        guide = qa.StyleGuide(max_line_width=args.max_line_width, max_cps=args.max_cps)
        report = qa.check(track, guide)
        if args.json:
            print(json.dumps({
                "total_cues": report.total_cues,
                "pass_rate": round(report.pass_rate, 4),
                "issues": [asdict(i) for i in report.issues],
            }, ensure_ascii=False, indent=2))
        else:
            print(qa.format_report(report))
        return 0 if not report.issues else 1

    if args.command == "shift":
        track = transforms.shift(track, args.by)
    elif args.command == "align":
        track = transforms.align_two_points(track, args.src_a, args.dst_a, args.src_b, args.dst_b)
    elif args.command == "clean":
        track = transforms.clean(track, strip_tags=not args.keep_tags, min_gap_ms=args.min_gap)
    formats.save(track, args.output)
    print(f"wrote {len(track)} cues to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

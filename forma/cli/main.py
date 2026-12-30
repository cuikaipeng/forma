"""Thin CLI adapter wiring `forma.engine` and `forma.themes`."""

from __future__ import annotations

import argparse
import json
import sys
import webbrowser
from pathlib import Path
from typing import List, Optional

from forma.engine import diff_reports, parse_remote_target, scan_target
from forma.model import FormaReport
from forma.model.version import __version__
from forma.themes import get_theme, list_themes

from .formatters import format_diff_summary, format_report_summary, format_themes_list

SUBCOMMANDS = {"scan", "inspect", "diff", "themes", "timeline"}


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="forma",
        description="Judge AI-written code by its beauty — turn any repository into living 3D art.",
    )
    parser.add_argument("-V", "--version", action="version", version=f"forma {__version__}")

    sub = parser.add_subparsers(dest="command")

    # scan (default command when given a path or remote URL directly)
    p_scan = sub.add_parser("scan", help="Scan a local repo or remote GitHub URL and generate an interactive 3D view.")
    p_scan.add_argument("path", nargs="?", default=".", help="Local path, GitHub URL, or owner/repo shorthand (default: .)")
    p_scan.add_argument("-t", "--theme", default="galaxy", help="Visual theme name (default: galaxy)")
    p_scan.add_argument("-o", "--out", default="", help="Output HTML path (default: .forma/<repo>-<theme>.html)")
    p_scan.add_argument("--ref", default="", help="Optional branch or tag when scanning a remote repository")
    p_scan.add_argument("--embed", action="store_true", help="Render compact inline embed HTML (<=412px height)")
    p_scan.add_argument("--open", dest="open_browser", action="store_true", help="Open generated HTML in browser")
    p_scan.add_argument("--snapshot", default="", help="Also save FormaReport JSON snapshot to this path")
    p_scan.add_argument("--timeline", type=int, default=0, metavar="N", help="Embed N historical Git commit snapshots for interactive playback")
    p_scan.add_argument("--json", dest="print_json", action="store_true", help="Print FormaReport JSON to stdout")
    p_scan.add_argument("--ignore", action="append", default=[], help="Extra directory name to ignore (repeatable)")

    # timeline
    p_tl = sub.add_parser("timeline", help="Sample Git history (local or remote) and render an evolution view.")
    p_tl.add_argument("path", nargs="?", default=".", help="Local Git repo, GitHub URL, or owner/repo shorthand (default: .)")
    p_tl.add_argument("-t", "--theme", default="plan", help="Visual theme name (default: plan)")
    p_tl.add_argument("-n", "--commits", type=int, default=8, help="Number of historical commits to sample (2-20, default: 8)")
    p_tl.add_argument("--ref", default="", help="Optional branch or tag when scanning a remote repository")
    p_tl.add_argument("-o", "--out", default="", help="Output HTML path (default: .forma/<repo>-<theme>-timeline.html)")
    p_tl.add_argument("--embed", action="store_true", help="Render compact inline embed HTML")
    p_tl.add_argument("--open", dest="open_browser", action="store_true", help="Open generated HTML in browser")
    p_tl.add_argument("--json", dest="print_json", action="store_true", help="Print FormaReport JSON with timeline")
    p_tl.add_argument("--ignore", action="append", default=[], help="Extra directory name to ignore (repeatable)")

    # inspect
    p_insp = sub.add_parser("inspect", help="Print fast architecture health summary without writing HTML.")
    p_insp.add_argument("path", nargs="?", default=".", help="Local path, GitHub URL, or owner/repo shorthand (default: .)")
    p_insp.add_argument("--ref", default="", help="Optional branch or tag when scanning a remote repository")
    p_insp.add_argument("--json", dest="print_json", action="store_true", help="Output FormaReport JSON")
    p_insp.add_argument("--snapshot", default="", help="Save FormaReport JSON snapshot to this path")
    p_insp.add_argument("--ignore", action="append", default=[], help="Extra directory name to ignore (repeatable)")

    # diff
    p_diff = sub.add_parser("diff", help="Compare a baseline snapshot against a current repo or second snapshot.")
    p_diff.add_argument("before", help="Path to baseline snapshot JSON file")
    p_diff.add_argument("after", nargs="?", default=".", help="Path to target repo directory or after snapshot JSON")
    p_diff.add_argument("--json", dest="print_json", action="store_true", help="Output DiffReport JSON")
    p_diff.add_argument(
        "--fail-on-drop",
        action="store_true",
        help="Exit with code 2 if score dropped or new circular dependencies appeared",
    )

    # themes
    sub.add_parser("themes", help="List all available pluggable 3D visual themes.")

    return parser


def _normalize_argv(argv: List[str]) -> List[str]:
    if not argv:
        return ["scan", "."]
    first = argv[0]
    if first in SUBCOMMANDS or first in {"-h", "--help", "-V", "--version"}:
        return argv
    return ["scan", *argv]


def _load_or_scan(target: str) -> FormaReport:
    p = Path(target)
    if p.is_file() and p.suffix.lower() == ".json":
        raw = json.loads(p.read_text(encoding="utf-8"))
        return FormaReport.from_dict(raw)
    return scan_target(target)


def _default_output_base(target: str) -> Path:
    if parse_remote_target(target) is not None:
        return Path.cwd()
    return Path(target).resolve()


def _safe_filename(name: str) -> str:
    return name.replace("/", "-").replace("\\", "-").strip("-") or "repo"


def _cmd_scan(args: argparse.Namespace) -> int:
    theme = get_theme(args.theme)
    tl_count = getattr(args, "timeline", 0) or 0
    report = scan_target(
        args.path,
        extra_ignore=args.ignore,
        include_timeline=tl_count > 1,
        timeline_frames=max(2, tl_count) if tl_count > 1 else 8,
        ref=(args.ref or None),
    )

    if args.snapshot:
        snap_path = Path(args.snapshot)
        snap_path.parent.mkdir(parents=True, exist_ok=True)
        snap_path.write_text(
            json.dumps(report.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    out_base = _default_output_base(args.path)
    out_path = (
        Path(args.out)
        if args.out
        else (out_base / ".forma" / f"{_safe_filename(report.summary.repo_name)}-{theme.info.name}.html")
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    html_content = theme.render(report, embed=args.embed)
    out_path.write_text(html_content, encoding="utf-8")

    if args.print_json:
        print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    else:
        print(format_report_summary(report, html_path=str(out_path.resolve()), theme_name=theme.info.name))

    if args.open_browser:
        webbrowser.open(out_path.resolve().as_uri())
    return 0


def _cmd_inspect(args: argparse.Namespace) -> int:
    report = scan_target(args.path, extra_ignore=args.ignore, ref=(args.ref or None))
    if args.snapshot:
        snap_path = Path(args.snapshot)
        snap_path.parent.mkdir(parents=True, exist_ok=True)
        snap_path.write_text(
            json.dumps(report.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    if args.print_json:
        print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    else:
        print(format_report_summary(report))
    return 0


def _cmd_diff(args: argparse.Namespace) -> int:
    before = _load_or_scan(args.before)
    after = _load_or_scan(args.after)
    result = diff_reports(before, after)

    if args.print_json:
        print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))
    else:
        print(format_diff_summary(result))

    if args.fail_on_drop and (result.score_delta < 0 or result.cycle_delta > 0):
        return 2
    return 0


def _cmd_timeline(args: argparse.Namespace) -> int:
    theme = get_theme(args.theme)
    report = scan_target(
        args.path,
        extra_ignore=args.ignore,
        include_timeline=True,
        timeline_frames=args.commits,
        ref=(args.ref or None),
    )
    out_base = _default_output_base(args.path)
    out_path = (
        Path(args.out)
        if args.out
        else (out_base / ".forma" / f"{_safe_filename(report.summary.repo_name)}-{theme.info.name}-timeline.html")
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(theme.render(report, embed=args.embed), encoding="utf-8")

    if args.print_json:
        print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    else:
        print(format_report_summary(report, html_path=str(out_path.resolve()), theme_name=theme.info.name))

    if args.open_browser:
        webbrowser.open(out_path.resolve().as_uri())
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    parser = _build_parser()
    args = parser.parse_args(_normalize_argv(raw))

    try:
        if args.command == "themes":
            print(format_themes_list(list_themes()))
            return 0
        if args.command == "inspect":
            return _cmd_inspect(args)
        if args.command == "diff":
            return _cmd_diff(args)
        if args.command == "timeline":
            return _cmd_timeline(args)
        return _cmd_scan(args)
    except (FileNotFoundError, KeyError, RuntimeError, ValueError) as exc:
        print(f"forma error: {exc}", file=sys.stderr)
        return 1

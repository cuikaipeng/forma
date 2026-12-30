"""Non-destructive Git history timeline sampler for architecture evolution playback.

Uses `git rev-list` and `git archive` (extracted into temporary directories via
stdlib `tarfile`) so the user's working tree and Git index are never touched.
"""

from __future__ import annotations

import io
import subprocess
import tarfile
import tempfile
from dataclasses import asdict
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from forma.model import FormaReport, TimelineFrame

ScanFn = Callable[[Path, Optional[Iterable[str]]], FormaReport]


def _run_git(repo_path: Path, args: List[str], binary: bool = False) -> Optional[Any]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_path), *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout if binary else proc.stdout.decode("utf-8", errors="replace").strip()


def _list_commits(repo_path: Path) -> List[str]:
    out = _run_git(repo_path, ["rev-list", "--first-parent", "--reverse", "HEAD"])
    commits = [line.strip() for line in (out or "").splitlines() if line.strip()]
    if len(commits) < 2:
        out_all = _run_git(repo_path, ["rev-list", "--reverse", "HEAD"])
        commits = [line.strip() for line in (out_all or "").splitlines() if line.strip()]
    return commits


def _sample_commits(commits: List[str], max_frames: int) -> List[str]:
    if len(commits) <= max_frames:
        return commits
    if max_frames <= 1:
        return [commits[-1]]
    indices = sorted(
        {
            round(i * (len(commits) - 1) / (max_frames - 1))
            for i in range(max_frames)
        }
    )
    return [commits[idx] for idx in indices]


def _commit_metadata(repo_path: Path, sha: str) -> Tuple[str, str, str]:
    raw = _run_git(repo_path, ["show", "-s", "--format=%h%x1f%cs%x1f%s", sha])
    if not raw:
        return sha[:8], "", ""
    parts = raw.split("\x1f", 2)
    short_sha = parts[0].strip() if len(parts) > 0 else sha[:8]
    date = parts[1].strip() if len(parts) > 1 else ""
    msg = parts[2].strip() if len(parts) > 2 else ""
    if len(msg) > 72:
        msg = msg[:69] + "..."
    return short_sha, date, msg


def _safe_extract_tar(raw_tar: bytes, dest: Path) -> None:
    dest_resolved = dest.resolve()
    with tarfile.open(fileobj=io.BytesIO(raw_tar), mode="r:") as tf:
        for member in tf.getmembers():
            if not (member.isfile() or member.isdir()):
                continue
            target = (dest_resolved / member.name).resolve()
            if not str(target).startswith(str(dest_resolved)):
                continue
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                src = tf.extractfile(member)
                if src is not None:
                    with src, open(target, "wb") as out_f:
                        out_f.write(src.read())


def _report_to_frame(
    report: FormaReport,
    commit: str,
    short_sha: str,
    date: str,
    message: str,
) -> TimelineFrame:
    ax = report.score.axiomatic
    compact_nodes: List[Dict[str, Any]] = []
    for n in report.nodes:
        compact_nodes.append(
            {
                "id": n.id,
                "label": n.label,
                "loc": n.loc,
                "files": n.files,
                "test_funcs": n.test_funcs,
                "role": n.role,
                "status": n.status.value,
                "ideal_status": n.ideal_status.value,
                "note": n.note,
                "real_pos": asdict(n.real_pos),
            }
        )
    compact_edges = [
        {"source": e.source, "target": e.target, "kind": e.kind.value}
        for e in report.edges
    ]
    return TimelineFrame(
        commit=commit,
        short_sha=short_sha,
        date=date,
        message=message,
        score=report.score.total,
        ideal_total=report.score.ideal_total,
        cycles=report.summary.cycle_count,
        prod_loc=report.summary.prod_loc,
        displayed_modules=report.summary.displayed_modules,
        edge_count=report.summary.edge_count,
        shield_ratio=report.summary.shield_ratio,
        independence=ax.independence if ax else report.score.total,
        information_quality=ax.information_quality if ax else report.score.total,
        core_id=report.core_id,
        nodes=compact_nodes,
        edges=compact_edges,
    )


def collect_git_timeline(
    repo_path: Path,
    scan_fn: ScanFn,
    *,
    live_report: FormaReport,
    max_frames: int = 8,
    extra_ignore: Optional[Iterable[str]] = None,
) -> List[TimelineFrame]:
    """Sample up to `max_frames` historical Git snapshots plus the live working state."""
    root = repo_path.resolve()
    clamped = max(2, min(20, max_frames))
    commits = _list_commits(root)
    if not commits:
        return []

    sampled = _sample_commits(commits, clamped)
    frames: List[TimelineFrame] = []
    head_sha = commits[-1]

    for idx, sha in enumerate(sampled):
        short_sha, date, msg = _commit_metadata(root, sha)
        is_latest = idx == len(sampled) - 1 and sha == head_sha
        if is_latest:
            frames.append(
                _report_to_frame(
                    live_report,
                    commit=sha,
                    short_sha=short_sha,
                    date=date,
                    message=msg or "HEAD (LIVE)",
                )
            )
            continue

        raw_tar = _run_git(root, ["archive", "--format=tar", sha], binary=True)
        if not raw_tar:
            continue
        with tempfile.TemporaryDirectory(prefix="forma_tl_") as tmp_dir:
            snap_root = Path(tmp_dir) / root.name
            snap_root.mkdir(parents=True, exist_ok=True)
            _safe_extract_tar(raw_tar, snap_root)
            try:
                snap_report = scan_fn(snap_root, extra_ignore)
            except (FileNotFoundError, ValueError, OSError):
                continue
            frames.append(_report_to_frame(snap_report, sha, short_sha, date, msg))

    return frames

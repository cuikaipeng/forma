"""Top-level scanning pipeline orchestrating analyzers, graph, scoring, and layout."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Optional

from forma.analyzers import scan_files
from forma.model import FormaReport, RepoSummary

from .graph import build_graph
from .layout import compute_layout
from .scoring import compute_beauty_score
from .timeline import collect_git_timeline

SCHEMA_VERSION = "1.0"


def scan_repository(
    repo_path: Path,
    extra_ignore: Optional[Iterable[str]] = None,
    *,
    include_timeline: bool = False,
    timeline_frames: int = 8,
) -> FormaReport:
    """Scan any repository deterministically into a theme-agnostic FormaReport."""
    root = repo_path.resolve()
    if not root.exists() or not root.is_dir():
        raise FileNotFoundError(f"Repository path does not exist or is not a directory: {root}")

    file_metrics, _ = scan_files(root, extra_ignore=extra_ignore)
    graph = build_graph(file_metrics)
    beauty, hotspots, shield_ratio = compute_beauty_score(graph)
    companions = compute_layout(graph)

    summary = RepoSummary(
        repo_name=root.name,
        repo_path=str(root),
        languages=graph.languages,
        prod_files=graph.prod_files,
        prod_loc=graph.prod_loc,
        test_files=graph.test_files,
        test_loc=graph.test_loc,
        test_funcs=graph.test_funcs,
        debris_files=graph.debris_files,
        debris_loc=graph.debris_loc,
        raw_modules=graph.raw_module_count,
        displayed_modules=len(graph.nodes),
        edge_count=len(graph.edges),
        cycle_count=len(graph.cycles),
        has_arch_guard=graph.has_arch_guard,
        shield_ratio=round(shield_ratio, 3),
    )

    report = FormaReport(
        schema_version=SCHEMA_VERSION,
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        summary=summary,
        score=beauty,
        core_id=graph.core_id,
        nodes=graph.nodes,
        edges=graph.edges,
        cycles=graph.cycles,
        hotspots=hotspots,
        split_companions=companions,
    )
    if include_timeline:
        report.timeline = collect_git_timeline(
            root,
            scan_repository,
            live_report=report,
            max_frames=timeline_frames,
            extra_ignore=extra_ignore,
        )
    return report

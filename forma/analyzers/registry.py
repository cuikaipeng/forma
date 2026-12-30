"""Pluggable analyzer registry and repository scanning entry point."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from forma.model import FileMetrics

from .base import LanguageAnalyzer, RepoContext, walk_repo_files
from .generic_analyzer import GenericAnalyzer
from .go_analyzer import GoAnalyzer
from .jvm_analyzer import JvmAnalyzer
from .python_analyzer import PythonAnalyzer
from .rust_analyzer import RustAnalyzer
from .swift_analyzer import SwiftAnalyzer
from .ts_analyzer import TypeScriptAnalyzer


def default_analyzers() -> List[LanguageAnalyzer]:
    """Return all built-in language analyzers."""
    return [
        GoAnalyzer(),
        PythonAnalyzer(),
        TypeScriptAnalyzer(),
        SwiftAnalyzer(),
        RustAnalyzer(),
        JvmAnalyzer(),
        GenericAnalyzer(),
    ]


def scan_files(
    repo_path: Path,
    analyzers: Optional[List[LanguageAnalyzer]] = None,
    extra_ignore: Optional[Iterable[str]] = None,
) -> Tuple[List[FileMetrics], RepoContext]:
    """Walk repo_path and extract FileMetrics via all matching language analyzers."""
    root = repo_path.resolve()
    raw_files, all_dirs = walk_repo_files(root, extra_ignore=extra_ignore)
    ctx = RepoContext(
        root=root,
        all_files={rel for rel, _ in raw_files},
        all_dirs=all_dirs,
    )

    active = analyzers if analyzers is not None else default_analyzers()
    ext_map: Dict[str, LanguageAnalyzer] = {}
    used: List[LanguageAnalyzer] = []
    for analyzer in active:
        for ext in analyzer.extensions:
            ext_map.setdefault(ext, analyzer)

    # Determine which analyzers actually have files present before calling prepare()
    present_analyzers = []
    seen_ids = set()
    for _, full in raw_files:
        a = ext_map.get(full.suffix.lower())
        if a is not None and id(a) not in seen_ids:
            seen_ids.add(id(a))
            present_analyzers.append(a)
    used = present_analyzers

    for analyzer in used:
        analyzer.prepare(ctx)

    metrics: List[FileMetrics] = []
    for rel, full in raw_files:
        analyzer = ext_map.get(full.suffix.lower())
        if analyzer is None:
            continue
        metrics.append(analyzer.analyze_file(rel, full, ctx))

    return metrics, ctx

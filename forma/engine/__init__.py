"""Layer 2 analysis, scoring, layout, and diff engine."""

from __future__ import annotations

from .axiomatic import compute_axiomatic_metrics, infer_module_role
from .diff import diff_reports
from .graph import GraphResult, build_graph, find_cycles
from .layout import compute_layout
from .pipeline import SCHEMA_VERSION, scan_repository, scan_target
from .remote import RemoteSpec, parse_remote_target, resolve_target
from .scoring import compute_beauty_score
from .timeline import collect_git_timeline

__all__ = [
    "GraphResult",
    "RemoteSpec",
    "SCHEMA_VERSION",
    "build_graph",
    "collect_git_timeline",
    "compute_axiomatic_metrics",
    "compute_beauty_score",
    "compute_layout",
    "diff_reports",
    "find_cycles",
    "infer_module_role",
    "parse_remote_target",
    "resolve_target",
    "scan_repository",
    "scan_target",
]

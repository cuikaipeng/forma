"""Core Intermediate Representation (IR) for forma scans, themes, and diffs.

Layer 0 rule: This module MUST depend only on the Python standard library and
`forma.model.status`. Never import analyzers, engine, themes, or cli here.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

from .status import EdgeKind, HealthGrade, NodeStatus


@dataclass
class FileMetrics:
    """Deterministic static metrics extracted from a single source file."""

    rel_path: str
    module_id: str
    language: str
    loc: int
    is_test: bool = False
    is_debris: bool = False
    imports: List[str] = field(default_factory=list)
    func_count: int = 0
    max_func_loc: int = 0
    long_funcs: int = 0
    max_type_methods: int = 0
    max_type_name: str = ""
    type_method_counts: Dict[str, int] = field(default_factory=dict)
    silent_errors: int = 0
    escape_hatches: int = 0
    panic_calls: int = 0
    todos: int = 0
    test_funcs: int = 0
    has_arch_guard: bool = False


@dataclass
class Point3D:
    """3D coordinate and visual radius for theme-agnostic spatial layout."""

    x: float
    y: float
    z: float
    r: float
    status: str
    alpha: float = 1.0


@dataclass
class ModuleNode:
    """Aggregated code module (package/directory/subsystem) in the Forma IR."""

    id: str
    label: str
    language: str
    loc: int
    files: int
    test_files: int = 0
    test_funcs: int = 0
    in_degree: int = 0
    out_degree: int = 0
    depth: int = 0
    max_file_loc: int = 0
    max_file: str = ""
    oversized_files: int = 0
    long_funcs: int = 0
    max_type_methods: int = 0
    max_type_name: str = ""
    silent_errors: int = 0
    escape_hatches: int = 0
    panic_calls: int = 0
    todos: int = 0
    in_cycle: bool = False
    is_debris: bool = False
    has_arch_guard: bool = False
    role: str = "module"  # core | ui | data | infra | cli | docs | module
    status: NodeStatus = NodeStatus.CLEAN
    ideal_status: NodeStatus = NodeStatus.CLEAN
    note: str = ""
    ideal_note: str = ""
    real_pos: Point3D = field(default_factory=lambda: Point3D(0.0, 0.0, 0.0, 5.0, "clean"))
    ideal_pos: Point3D = field(default_factory=lambda: Point3D(0.0, 0.0, 0.0, 5.0, "clean"))


@dataclass
class DepEdge:
    """Directed internal dependency between two modules."""

    source: str
    target: str
    kind: EdgeKind = EdgeKind.CLEAN
    weight: int = 1


@dataclass
class SplitCompanion:
    """Simulated companion module spawned when a giant/anomaly splits in Ideal mode."""

    parent_id: str
    ox: float
    oy: float
    oz: float
    r: float


@dataclass
class CycleGroup:
    """Strongly connected component representing a circular dependency knot."""

    members: List[str] = field(default_factory=list)


@dataclass
class ScoreDimension:
    """Single transparent dimension contributing to the 0-100 Beauty Score."""

    key: str
    label: str
    score: float
    max_score: float
    summary: str


@dataclass
class AxiomaticMetrics:
    """MIT Axiomatic Design dual-axis summary (Independence x Information Quality)."""

    independence: int  # Axiom 1 (0-100): decoupling, acyclicity, clear boundaries
    information_quality: int  # Axiom 2 (0-100): low entropy, modularity, protection
    independence_summary: str = ""
    information_summary: str = ""


@dataclass
class TimelineFrame:
    """Compact historical snapshot along a repository's Git evolution."""

    commit: str
    short_sha: str
    date: str
    message: str
    score: int
    ideal_total: int
    cycles: int
    prod_loc: int
    displayed_modules: int
    edge_count: int
    shield_ratio: float
    independence: int
    information_quality: int
    core_id: str = ""
    nodes: List[Dict[str, Any]] = field(default_factory=list)
    edges: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class BeautyScore:
    """Overall deterministic beauty score and ideal-refactored projection."""

    total: int
    ideal_total: int
    grade: HealthGrade
    grade_label: str
    grade_label_en: str
    ideal_grade_label: str
    headline: str
    ideal_headline: str
    verdict: str
    ideal_verdict: str
    dimensions: List[ScoreDimension] = field(default_factory=list)
    axiomatic: Optional[AxiomaticMetrics] = None


@dataclass
class HotspotSummary:
    """Top visual imperfection highlighted in plain language."""

    module_id: str
    label: str
    status: str
    severity: float
    reason: str
    suggestion: str


@dataclass
class RepoSummary:
    """High-level repository counts."""

    repo_name: str
    repo_path: str
    languages: Dict[str, int] = field(default_factory=dict)
    prod_files: int = 0
    prod_loc: int = 0
    test_files: int = 0
    test_loc: int = 0
    test_funcs: int = 0
    debris_files: int = 0
    debris_loc: int = 0
    raw_modules: int = 0
    displayed_modules: int = 0
    edge_count: int = 0
    cycle_count: int = 0
    has_arch_guard: bool = False
    shield_ratio: float = 0.0


@dataclass
class FormaReport:
    """Complete theme-agnostic scan IR emitted by engine and consumed by themes."""

    schema_version: str
    generated_at: str
    summary: RepoSummary
    score: BeautyScore
    core_id: str
    nodes: List[ModuleNode] = field(default_factory=list)
    edges: List[DepEdge] = field(default_factory=list)
    cycles: List[CycleGroup] = field(default_factory=list)
    hotspots: List[HotspotSummary] = field(default_factory=list)
    split_companions: List[SplitCompanion] = field(default_factory=list)
    timeline: List[TimelineFrame] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize report into a plain JSON-safe dict."""
        data = asdict(self)
        data["score"]["grade"] = self.score.grade.value
        for node in data["nodes"]:
            node["status"] = node["status"].value if isinstance(node["status"], NodeStatus) else node["status"]
            node["ideal_status"] = (
                node["ideal_status"].value if isinstance(node["ideal_status"], NodeStatus) else node["ideal_status"]
            )
        for edge in data["edges"]:
            edge["kind"] = edge["kind"].value if isinstance(edge["kind"], EdgeKind) else edge["kind"]
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FormaReport":
        """Rehydrate a FormaReport from a serialized snapshot dict."""
        summary = RepoSummary(**data["summary"])
        score_raw = dict(data["score"])
        dims = [ScoreDimension(**d) for d in score_raw.pop("dimensions", [])]
        ax_raw = score_raw.pop("axiomatic", None)
        axiomatic = AxiomaticMetrics(**ax_raw) if isinstance(ax_raw, dict) else None
        score_raw["grade"] = HealthGrade(score_raw["grade"])
        score = BeautyScore(**score_raw, dimensions=dims, axiomatic=axiomatic)

        nodes: List[ModuleNode] = []
        for nr in data.get("nodes", []):
            nd = dict(nr)
            nd["status"] = NodeStatus(nd["status"])
            nd["ideal_status"] = NodeStatus(nd.get("ideal_status", "clean"))
            nd["real_pos"] = Point3D(**nd["real_pos"])
            nd["ideal_pos"] = Point3D(**nd["ideal_pos"])
            nodes.append(ModuleNode(**nd))

        edges = [
            DepEdge(
                source=e["source"],
                target=e["target"],
                kind=EdgeKind(e.get("kind", "clean")),
                weight=e.get("weight", 1),
            )
            for e in data.get("edges", [])
        ]
        cycles = [CycleGroup(**c) for c in data.get("cycles", [])]
        hotspots = [HotspotSummary(**h) for h in data.get("hotspots", [])]
        splits = [SplitCompanion(**s) for s in data.get("split_companions", [])]
        timeline = [TimelineFrame(**tf) for tf in data.get("timeline", [])]

        return cls(
            schema_version=data.get("schema_version", "1.0"),
            generated_at=data.get("generated_at", ""),
            summary=summary,
            score=score,
            core_id=data.get("core_id", ""),
            nodes=nodes,
            edges=edges,
            cycles=cycles,
            hotspots=hotspots,
            split_companions=splits,
            timeline=timeline,
        )


@dataclass
class ModuleDiff:
    """Change summary for a single module between two forma snapshots."""

    module_id: str
    change_type: str  # "added" | "removed" | "degraded" | "improved" | "bloated"
    loc_delta: int
    before_status: Optional[str] = None
    after_status: Optional[str] = None
    detail: str = ""


@dataclass
class DiffReport:
    """Before/after comparison between two FormaReports."""

    repo_name: str
    before_score: int
    after_score: int
    score_delta: int
    before_cycles: int
    after_cycles: int
    cycle_delta: int
    before_hotspots: int
    after_hotspots: int
    verdict: str
    changes: List[ModuleDiff] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

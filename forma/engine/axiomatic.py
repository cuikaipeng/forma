"""MIT Axiomatic Design metrics and semantic architectural role classification.

Maps forma's deterministic metrics onto Nam P. Suh's two design axioms:
- Axiom 1 (Independence): Decoupling, acyclicity, and clean core-to-edge layering.
- Axiom 2 (Information Quality): Low entropy, bounded module size, hygiene, and test shields.
"""

from __future__ import annotations

import re
from typing import Dict, List

from forma.model import AxiomaticMetrics, ModuleNode, ScoreDimension

_UI_TOKENS = {
    "ui", "uikit", "view", "views", "screen", "screens", "page", "pages",
    "component", "components", "widget", "widgets", "frontend", "web",
    "desktop", "ios", "android", "mobile", "theme", "themes", "editor",
    "render", "renderer", "canvas", "css", "layout", "icon", "icons",
    "dynicon", "emoji", "viz", "dbui", "features", "app", "apps",
}

_DATA_TOKENS = {
    "db", "database", "store", "storage", "repo", "repository", "model",
    "models", "schema", "cache", "sql", "sqlite", "migrations", "state",
    "codec", "io", "sync", "history", "data", "entity", "entities", "orm",
}

_INFRA_TOKENS = {
    "engine", "runtime", "server", "syncserver", "api", "rpc", "net",
    "network", "http", "grpc", "auth", "crypto", "agent", "worker",
    "plugin", "plugins", "sdk", "pipeline", "analyzer", "analyzers",
    "core", "kernel", "scheduler", "service", "services", "gateway",
}

_CLI_TOKENS = {
    "cli", "cmd", "bin", "command", "commands", "shell", "main", "tool", "tools",
}

_DOCS_TOKENS = {
    "doc", "docs", "example", "examples", "sample", "samples", "demo",
    "poc", "bench", "benchmark", "script", "scripts", "config", "configs",
    "i18n", "locale", "locales", "assets", "skill", "skills",
}


def _tokenize_path(module_id: str) -> List[str]:
    return [tok for tok in re.split(r"[/._\-]+", module_id.lower()) if tok]


def infer_module_role(node: ModuleNode, core_id: str) -> str:
    """Deterministically infer a module's semantic architectural role."""
    if node.id == core_id:
        return "core"
    if node.is_debris:
        return "docs"

    tokens = _tokenize_path(node.id)
    tail = tokens[-1] if tokens else ""

    # Strongest signal from the leaf segment first, then full path
    if tail in _CLI_TOKENS or "cmd" in tokens or "cli" in tokens:
        return "cli"
    if tail in _DOCS_TOKENS:
        return "docs"
    if tail in _DATA_TOKENS:
        return "data"
    if tail in _UI_TOKENS:
        return "ui"
    if tail in _INFRA_TOKENS:
        return "infra"

    tok_set = set(tokens)
    if tok_set & _DATA_TOKENS:
        return "data"
    if tok_set & _UI_TOKENS:
        return "ui"
    if tok_set & _INFRA_TOKENS:
        return "infra"
    if tok_set & _DOCS_TOKENS:
        return "docs"

    if node.in_degree >= 5 and node.out_degree <= 2:
        return "core"
    if node.depth <= 1 and node.in_degree >= 2:
        return "infra"
    return "module"


def compute_axiomatic_metrics(
    dimensions: List[ScoreDimension],
    cycle_count: int,
    max_fanout: int,
) -> AxiomaticMetrics:
    """Project the 5 forma dimensions onto MIT Axiomatic Design's dual axes."""
    by_key: Dict[str, ScoreDimension] = {d.key: d for d in dimensions}

    # Axiom 1: Independence = Order (25) + Cohesion (15) -> normalized 0..100
    order = by_key.get("order")
    cohesion = by_key.get("cohesion")
    ind_earned = (order.score if order else 15.0) + (cohesion.score if cohesion else 10.0)
    ind_max = (order.max_score if order else 25.0) + (cohesion.max_score if cohesion else 15.0)
    independence = max(5, min(100, int(round((ind_earned / max(1.0, ind_max)) * 100.0))))

    # Axiom 2: Information Quality = Balance (25) + Shield (20) + Purity (15) -> 0..100
    balance = by_key.get("balance")
    shield = by_key.get("shield")
    purity = by_key.get("purity")
    info_earned = (
        (balance.score if balance else 15.0)
        + (shield.score if shield else 10.0)
        + (purity.score if purity else 10.0)
    )
    info_max = (
        (balance.max_score if balance else 25.0)
        + (shield.max_score if shield else 20.0)
        + (purity.max_score if purity else 15.0)
    )
    information_quality = max(5, min(100, int(round((info_earned / max(1.0, info_max)) * 100.0))))

    if cycle_count > 0:
        ind_summary = f"存在 {cycle_count} 处循环耦合，违反独立性公理"
    elif max_fanout > 12:
        ind_summary = f"无循环依赖，但局部节点扇出达 {max_fanout} 条"
    else:
        ind_summary = "职责边界清晰、单向解耦，高度契合独立性公理"

    if information_quality >= 88:
        info_summary = "体量克制、测试护盾在线，认知熵极低"
    elif information_quality >= 70:
        info_summary = "主体清爽，局部巨块或未覆盖区域拉高了信息熵"
    else:
        info_summary = "超大文件或裸奔模块较多，修改预测成本偏高"

    return AxiomaticMetrics(
        independence=independence,
        information_quality=information_quality,
        independence_summary=ind_summary,
        information_summary=info_summary,
    )

"""Visual and architectural health taxonomy for forma."""

from __future__ import annotations

from enum import Enum
from typing import Tuple


class NodeStatus(str, Enum):
    """Theme-agnostic visual status of a code module."""

    STAR = "star"          # Foundational or exceptionally clean, well-shielded core
    CLEAN = "clean"        # Healthy, balanced module
    SATELLITE = "sat"      # Crisp, compact leaf/internal satellite module
    WARN = "warn"          # Mildly heavy or missing test shield
    GIANT = "giant"        # Bloated monolith pulling visual balance off-axis
    ANOMALY = "anomaly"    # Unprotected high-risk hotspot or heavy smell concentration
    CYCLE = "cycle"        # Entangled in a circular dependency knot
    DEBRIS = "debris"      # Peripheral experimental/orphan residue (e.g. poc/, legacy/)


class EdgeKind(str, Enum):
    """Visual category of a directed dependency edge."""

    CLEAN = "clean"        # Unidirectional healthy dependency
    GIANT = "giant"        # High-fan-out ray pulled by a bloated monolith
    ANOMALY = "anomaly"    # Edge connected to an unstable/unshielded hotspot
    CYCLE = "cycle"        # Bidirectional or circular tangle


class HealthGrade(str, Enum):
    """Human-intuitive quality tier (zero jargon)."""

    RADIANT = "radiant"    # 90-100: Luminous order
    HARMONIC = "harmonic"  # 75-89: Clean core, minor visual imbalance
    STRAINED = "strained"  # 60-74: Visible bloat or tension
    TANGLED = "tangled"    # 40-59: Heavy knots, cracks, or tilted mass
    CHAOTIC = "chaotic"    # 0-39: Collapsed structure


def grade_for_score(score: int) -> Tuple[HealthGrade, str, str]:
    """Return (grade, zh_label, en_label) for a 0-100 beauty score."""
    if score >= 90:
        return HealthGrade.RADIANT, "璀璨秩序", "Radiant Order"
    if score >= 75:
        return HealthGrade.HARMONIC, "中上偏优", "Harmonic"
    if score >= 60:
        return HealthGrade.STRAINED, "局部失衡", "Strained"
    if score >= 40:
        return HealthGrade.TANGLED, "纠缠偏胖", "Tangled"
    return HealthGrade.CHAOTIC, "结构失控", "Chaotic"

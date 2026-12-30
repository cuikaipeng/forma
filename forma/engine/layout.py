"""Deterministic 3D spatial layout and ideal-refactoring companion simulation."""

from __future__ import annotations

import math
from typing import Dict, List

from forma.model import ModuleNode, NodeStatus, Point3D, SplitCompanion

from .graph import GraphResult


def _node_radius(n: ModuleNode, ideal: bool) -> float:
    base = 3.2 + math.sqrt(max(40, n.loc)) * 0.072
    if ideal:
        if n.status == NodeStatus.STAR:
            return min(13.5, max(8.5, base))
        if n.status in {NodeStatus.GIANT, NodeStatus.ANOMALY, NodeStatus.CYCLE}:
            return 8.4
        return min(10.5, max(3.6, base))

    if n.status == NodeStatus.STAR:
        return min(14.0, max(10.0, base + 2.5))
    if n.status == NodeStatus.GIANT:
        return min(30.0, max(22.0, 16.0 + math.sqrt(n.loc) * 0.085))
    if n.status == NodeStatus.ANOMALY:
        return min(26.0, max(19.0, 14.0 + math.sqrt(n.loc) * 0.085))
    if n.status == NodeStatus.CYCLE:
        return min(18.0, max(11.0, base + 4.5))
    if n.status == NodeStatus.DEBRIS:
        return 3.4
    return min(13.0, max(3.4, base))


def compute_layout(graph: GraphResult) -> List[SplitCompanion]:
    """Populate deterministic real_pos & ideal_pos on all nodes + SplitCompanions."""
    nodes = graph.nodes
    if not nodes:
        return []

    core_id = graph.core_id
    debris = [n for n in nodes if n.is_debris]
    hotspots = [
        n for n in nodes
        if not n.is_debris
        and n.id != core_id
        and n.status in {NodeStatus.GIANT, NodeStatus.ANOMALY}
    ]
    cycles = [
        n for n in nodes
        if not n.is_debris
        and n.id != core_id
        and n.status == NodeStatus.CYCLE
    ]
    regular = [
        n for n in nodes
        if not n.is_debris
        and n.id != core_id
        and n.status not in {NodeStatus.GIANT, NodeStatus.ANOMALY, NodeStatus.CYCLE}
    ]

    # Partition regular nodes into Inner Ring (depth <= 1 or high in_degree) and Outer Ring
    inner = [n for n in regular if n.depth <= 1 or n.in_degree >= 3]
    outer = [n for n in regular if n not in inner]
    # Balance if everything ended up in one ring
    if len(inner) > 12:
        inner.sort(key=lambda n: (-n.in_degree, -n.loc, n.id))
        outer = inner[10:] + outer
        inner = inner[:10]
    elif not inner and len(outer) > 3:
        outer.sort(key=lambda n: (-n.in_degree, -n.loc, n.id))
        take = max(2, min(6, len(outer) // 2))
        inner = outer[:take]
        outer = outer[take:]

    inner.sort(key=lambda n: n.id)
    outer.sort(key=lambda n: n.id)
    hotspots.sort(key=lambda n: (-n.loc, n.id))
    cycles.sort(key=lambda n: n.id)

    # 1. Center core star
    for n in nodes:
        if n.id == core_id:
            off = 18.0 if n.status in {NodeStatus.CYCLE, NodeStatus.GIANT} else 0.0
            n.real_pos = Point3D(
                x=round(off, 2),
                y=round(-off * 0.5, 2),
                z=0.0,
                r=round(_node_radius(n, ideal=False), 2),
                status=n.status.value,
                alpha=1.0,
            )
            n.ideal_pos = Point3D(
                x=0.0,
                y=0.0,
                z=0.0,
                r=round(_node_radius(n, ideal=True), 2),
                status=n.ideal_status.value,
                alpha=1.0,
            )

    # 2. Inner ring (R = 108)
    n_in = max(1, len(inner))
    for idx, n in enumerate(inner):
        ang = (idx / n_in) * math.pi * 2.0 - 0.8
        r_ring = 106.0
        y_off = math.sin(ang * 2.0) * 12.0
        n.real_pos = Point3D(
            x=round(math.cos(ang) * r_ring, 2),
            y=round(y_off, 2),
            z=round(math.sin(ang) * r_ring, 2),
            r=round(_node_radius(n, ideal=False), 2),
            status=n.status.value,
            alpha=1.0,
        )
        n.ideal_pos = Point3D(
            x=round(math.cos(ang) * r_ring, 2),
            y=round(y_off * 0.7, 2),
            z=round(math.sin(ang) * r_ring, 2),
            r=round(_node_radius(n, ideal=True), 2),
            status=n.ideal_status.value,
            alpha=1.0,
        )

    # 3. Outer ring (R = 192..216)
    n_out = max(1, len(outer))
    has_hotspots = len(hotspots) > 0
    for idx, n in enumerate(outer):
        # In real mode, leave dramatic northern stage open for giant/anomaly hotspots
        real_start = 0.28 if has_hotspots else 0.0
        real_span = math.pi * 1.42 if has_hotspots else math.pi * 2.0
        real_ang = real_start + (idx / n_out) * real_span
        ideal_ang = (idx / n_out) * math.pi * 2.0 + 0.18
        r_ring = 190.0 + (idx % 3) * 13.0
        n.real_pos = Point3D(
            x=round(math.cos(real_ang) * r_ring, 2),
            y=round(math.cos(real_ang * 3.0) * 12.0, 2),
            z=round(math.sin(real_ang) * r_ring, 2),
            r=round(_node_radius(n, ideal=False), 2),
            status=n.status.value,
            alpha=1.0,
        )
        n.ideal_pos = Point3D(
            x=round(math.cos(ideal_ang) * r_ring, 2),
            y=round(math.cos(ideal_ang * 3.0) * 9.0, 2),
            z=round(math.sin(ideal_ang) * r_ring, 2),
            r=round(_node_radius(n, ideal=True), 2),
            status=n.ideal_status.value,
            alpha=1.0,
        )

    # 4. Hotspots (giants & anomalies): dramatic off-plane looming mass in real -> balanced in ideal
    companions: List[SplitCompanion] = []
    # Preferred dramatic flanking angles (upper-right, upper-left, then symmetric arc)
    hotspot_angles = [-0.28, -2.86, -1.57, -0.92, -2.22, 0.35]
    for idx, n in enumerate(hotspots):
        ang = hotspot_angles[idx % len(hotspot_angles)] + (idx // len(hotspot_angles)) * 0.25
        real_r = 246.0 + (idx % 2) * 14.0
        ideal_r = 208.0
        n.real_pos = Point3D(
            x=round(math.cos(ang) * real_r, 2),
            y=round(-54.0 + (idx % 2) * 10.0, 2),
            z=round(math.sin(ang) * real_r, 2),
            r=round(_node_radius(n, ideal=False), 2),
            status=n.status.value,
            alpha=1.0,
        )
        n.ideal_pos = Point3D(
            x=round(math.cos(ang) * ideal_r, 2),
            y=round(-8.0 + (idx % 2) * 6.0, 2),
            z=round(math.sin(ang) * ideal_r, 2),
            r=round(_node_radius(n, ideal=True), 2),
            status=n.ideal_status.value,
            alpha=1.0,
        )

        # Spawn 3-5 companion nodes when this giant/anomaly splits in Ideal mode
        count = 5 if n.status == NodeStatus.GIANT else 3
        for k in range(count):
            ca = (k / count) * math.pi * 2.0 + idx * 0.7
            dist = 44.0 + (k % 2) * 14.0
            companions.append(
                SplitCompanion(
                    parent_id=n.id,
                    ox=round(math.cos(ca) * dist, 2),
                    oy=round(((k % 3) - 1) * 26.0, 2),
                    oz=round(math.sin(ca) * dist, 2),
                    r=round(5.4 - k * 0.25, 2),
                )
            )

    # 5. Cycle nodes: tense elevated knot in real -> relaxed clean ring in ideal
    n_cyc = max(1, len(cycles))
    for idx, n in enumerate(cycles):
        ang = -1.2 + (idx / n_cyc) * math.pi * 1.4
        n.real_pos = Point3D(
            x=round(math.cos(ang) * 142.0, 2),
            y=round(-36.0 + (idx % 2) * 18.0, 2),
            z=round(math.sin(ang) * 142.0, 2),
            r=round(_node_radius(n, ideal=False), 2),
            status=n.status.value,
            alpha=1.0,
        )
        ideal_ang = (idx / n_cyc) * math.pi * 2.0 + 0.5
        n.ideal_pos = Point3D(
            x=round(math.cos(ideal_ang) * 155.0, 2),
            y=0.0,
            z=round(math.sin(ideal_ang) * 155.0, 2),
            r=round(_node_radius(n, ideal=True), 2),
            status=n.ideal_status.value,
            alpha=1.0,
        )

    # 6. Outer debris asteroid belt (fades out in Ideal mode)
    for idx, n in enumerate(debris):
        da = -2.0 + idx * 0.32
        n.real_pos = Point3D(
            x=round(math.cos(da) * 288.0, 2),
            y=round(-60.0 + (idx % 2) * 24.0, 2),
            z=round(math.sin(da) * 288.0, 2),
            r=3.4,
            status=NodeStatus.DEBRIS.value,
            alpha=0.72,
        )
        n.ideal_pos = Point3D(
            x=round(math.cos(da) * 410.0, 2),
            y=-70.0,
            z=round(math.sin(da) * 410.0, 2),
            r=2.5,
            status=NodeStatus.DEBRIS.value,
            alpha=0.0,
        )

    return companions

"""Baseline snapshot diffing for before/after AI code quality gates."""

from __future__ import annotations

from typing import Dict, List

from forma.model import DiffReport, FormaReport, ModuleDiff, NodeStatus

SEVERITY_RANK: Dict[str, int] = {
    NodeStatus.STAR.value: 0,
    NodeStatus.SATELLITE.value: 1,
    NodeStatus.CLEAN.value: 1,
    NodeStatus.DEBRIS.value: 2,
    NodeStatus.WARN.value: 3,
    NodeStatus.ANOMALY.value: 4,
    NodeStatus.GIANT.value: 5,
    NodeStatus.CYCLE.value: 6,
}


def diff_reports(before: FormaReport, after: FormaReport) -> DiffReport:
    """Compare two FormaReports and highlight score deltas and structural regressions."""
    before_map = {n.id: n for n in before.nodes}
    after_map = {n.id: n for n in after.nodes}
    changes: List[ModuleDiff] = []

    for mid in sorted(set(before_map) | set(after_map)):
        bn = before_map.get(mid)
        an = after_map.get(mid)
        if bn is None and an is not None:
            sev = SEVERITY_RANK.get(an.status.value, 1)
            ctype = "degraded" if sev >= 4 else "added"
            changes.append(
                ModuleDiff(
                    module_id=mid,
                    change_type=ctype,
                    loc_delta=an.loc,
                    before_status=None,
                    after_status=an.status.value,
                    detail=f"新增模块（{an.loc:,} 行，状态：{an.status.value}）",
                )
            )
        elif bn is not None and an is None:
            changes.append(
                ModuleDiff(
                    module_id=mid,
                    change_type="removed",
                    loc_delta=-bn.loc,
                    before_status=bn.status.value,
                    after_status=None,
                    detail=f"已移除模块（原 {bn.loc:,} 行）",
                )
            )
        elif bn is not None and an is not None:
            loc_delta = an.loc - bn.loc
            b_rank = SEVERITY_RANK.get(bn.status.value, 1)
            a_rank = SEVERITY_RANK.get(an.status.value, 1)
            if a_rank > b_rank:
                changes.append(
                    ModuleDiff(
                        module_id=mid,
                        change_type="degraded",
                        loc_delta=loc_delta,
                        before_status=bn.status.value,
                        after_status=an.status.value,
                        detail=f"状态恶化：{bn.status.value} → {an.status.value}（{loc_delta:+,} 行）",
                    )
                )
            elif a_rank < b_rank:
                changes.append(
                    ModuleDiff(
                        module_id=mid,
                        change_type="improved",
                        loc_delta=loc_delta,
                        before_status=bn.status.value,
                        after_status=an.status.value,
                        detail=f"成功瘦身改善：{bn.status.value} → {an.status.value}（{loc_delta:+,} 行）",
                    )
                )
            elif loc_delta >= 600:
                changes.append(
                    ModuleDiff(
                        module_id=mid,
                        change_type="bloated",
                        loc_delta=loc_delta,
                        before_status=bn.status.value,
                        after_status=an.status.value,
                        detail=f"体积快速膨胀 +{loc_delta:,} 行（现 {an.loc:,} 行）",
                    )
                )

    score_delta = after.score.total - before.score.total
    cycle_delta = after.summary.cycle_count - before.summary.cycle_count
    degraded_cnt = sum(1 for c in changes if c.change_type in {"degraded", "bloated"})

    if score_delta > 0 and cycle_delta <= 0 and degraded_cnt == 0:
        verdict = f"形态进化！美感分提升 +{score_delta} 分（{before.score.total} → {after.score.total}）"
    elif score_delta < 0 or cycle_delta > 0 or degraded_cnt > 0:
        verdict = (
            f"形态退化警示：美感分 {score_delta:+d}（{before.score.total} → {after.score.total}），"
            f"新增 {degraded_cnt} 处恶化/膨胀点"
        )
    else:
        verdict = f"形态保持平稳（{after.score.total} 分），无结构退化"

    order = {"degraded": 0, "bloated": 1, "improved": 2, "added": 3, "removed": 4}
    changes.sort(key=lambda c: (order.get(c.change_type, 9), -abs(c.loc_delta), c.module_id))

    return DiffReport(
        repo_name=after.summary.repo_name,
        before_score=before.score.total,
        after_score=after.score.total,
        score_delta=score_delta,
        before_cycles=before.summary.cycle_count,
        after_cycles=after.summary.cycle_count,
        cycle_delta=cycle_delta,
        before_hotspots=len(before.hotspots),
        after_hotspots=len(after.hotspots),
        verdict=verdict,
        changes=changes,
    )

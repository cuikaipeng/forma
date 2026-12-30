"""Deterministic Beauty Scoring (0-100), node classification, and plain-language diagnosis."""

from __future__ import annotations

from typing import Dict, List, Tuple

from forma.model import (
    BeautyScore,
    DepEdge,
    EdgeKind,
    HotspotSummary,
    ModuleNode,
    NodeStatus,
    ScoreDimension,
    grade_for_score,
)

from .axiomatic import compute_axiomatic_metrics, infer_module_role
from .graph import GraphResult


def _classify_nodes(graph: GraphResult) -> Tuple[List[HotspotSummary], float]:
    """Assign visual NodeStatus, plain-language notes, and compute shield ratio."""
    prod_nodes = [n for n in graph.nodes if not n.is_debris]
    total_loc = max(1, sum(n.loc for n in prod_nodes))
    prod_count = max(1, len(prod_nodes))
    hotspots: List[HotspotSummary] = []

    shielded_loc = 0
    for n in graph.nodes:
        n.role = infer_module_role(n, graph.core_id)
        has_shield = n.test_files > 0 or n.test_funcs > 0
        if not n.is_debris and has_shield:
            shielded_loc += n.loc

        loc_share = n.loc / total_loc
        kloc = max(0.5, n.loc / 1000.0)
        smell_density = (n.silent_errors + n.escape_hatches * 1.2 + n.panic_calls * 2.5) / kloc

        if n.is_debris:
            n.status = NodeStatus.DEBRIS
            n.ideal_status = NodeStatus.DEBRIS
            n.note = f"外围历史或实验残片（{n.files} 文件 · {n.loc:,} 行），可按需归档清理"
            n.ideal_note = "外围碎石已归档清理，视觉边界更清爽"
            continue

        is_giant = (
            (n.loc >= 10000 and (n.files >= 20 or n.out_degree >= 8))
            or (n.max_type_methods >= 120)
            or (n.loc >= 4000 and loc_share >= 0.48 and prod_count >= 5)
            or (n.out_degree >= 16 and n.loc >= 3500)
        )
        is_anomaly = (
            (not has_shield and (n.max_file_loc >= 1200 or (n.loc >= 4000 and n.max_file_loc >= 700)))
            or (n.max_file_loc >= 1800)
            or (smell_density >= 28.0 and n.loc >= 1200)
        )
        is_warn = (
            (n.max_file_loc >= 800)
            or (not has_shield and n.loc >= 1200)
            or (n.long_funcs >= 6)
            or (n.out_degree >= 10)
            or (smell_density >= 18.0 and n.loc >= 600)
        )

        if n.in_cycle:
            n.status = NodeStatus.CYCLE
            n.ideal_status = NodeStatus.CLEAN
            n.note = f"陷入循环互相拉扯（{n.loc:,} 行），改一处容易牵连整条链路"
            n.ideal_note = "循环死结已解开，恢复单向顺滑秩序"
            hotspots.append(
                HotspotSummary(
                    module_id=n.id,
                    label=n.label,
                    status=n.status.value,
                    severity=95.0 + n.loc / 2000.0,
                    reason="与其他模块形成双向循环依赖死结",
                    suggestion="抽离共享接口或数据契约到更底层，斩断反向引用",
                )
            )
        elif is_giant:
            n.status = NodeStatus.GIANT
            n.ideal_status = NodeStatus.STAR if has_shield else NodeStatus.CLEAN
            details: List[str] = [f"{n.files} 文件 {n.loc:,} 行挤在一起"]
            if n.max_type_methods >= 80:
                details.append(f"单个对象 {n.max_type_name} 背着 {n.max_type_methods} 个动作")
            if n.out_degree >= 8:
                details.append(f"向外拉扯 {n.out_degree} 条连线")
            n.note = "超重失衡源：" + "，".join(details) + "！"
            n.ideal_note = "按职责拆瘦成独立小模块后，重心立刻回正"
            hotspots.append(
                HotspotSummary(
                    module_id=n.id,
                    label=n.label,
                    status=n.status.value,
                    severity=90.0 + loc_share * 40.0 + n.out_degree,
                    reason="；".join(details),
                    suggestion="按子功能拆分成多个职责单一的小模块，削减核心协调体体积",
                )
            )
        elif is_anomaly:
            n.status = NodeStatus.ANOMALY
            n.ideal_status = NodeStatus.CLEAN
            reasons: List[str] = []
            if not has_shield:
                reasons.append("0 测试护盾")
            if n.max_file_loc >= 1000:
                reasons.append(f"单文件飙到 {n.max_file_loc:,} 行")
            if smell_density >= 28.0:
                reasons.append("隐患密度偏高")
            if not reasons:
                reasons.append(f"体积偏胖（{n.loc:,} 行）且缺少保护")
            n.note = "高危失衡点：" + "，".join(reasons) + "，正在向外散发不稳定躁动！"
            n.ideal_note = "超大文件拆分并补齐测试护盾后，恢复清澈稳态"
            hotspots.append(
                HotspotSummary(
                    module_id=n.id,
                    label=n.label,
                    status=n.status.value,
                    severity=84.0 + n.max_file_loc / 100.0 + (12.0 if not has_shield else 0.0),
                    reason="，".join(reasons),
                    suggestion="优先拆分超长单文件，并为核心路径补齐自动化测试保护",
                )
            )
        elif is_warn:
            n.status = NodeStatus.WARN
            n.ideal_status = NodeStatus.CLEAN
            warns: List[str] = []
            if not has_shield and n.loc >= 1000:
                warns.append("缺少测试保护光环")
            if n.max_file_loc >= 800:
                warns.append(f"最胖文件达 {n.max_file_loc:,} 行")
            if n.long_funcs >= 6:
                warns.append(f"含 {n.long_funcs} 个超长函数")
            if not warns:
                warns.append("连线或局部复杂度偏重")
            n.note = f"轻度偏重（{n.loc:,} 行）：" + "、".join(warns)
            n.ideal_note = "适度精简并点亮测试护盾后即达清澈态"
            hotspots.append(
                HotspotSummary(
                    module_id=n.id,
                    label=n.label,
                    status=n.status.value,
                    severity=42.0 + n.loc / 400.0,
                    reason="、".join(warns),
                    suggestion="拆短超长函数/文件并补充基础测试",
                )
            )
        elif n.id == graph.core_id:
            n.status = NodeStatus.STAR
            n.ideal_status = NodeStatus.STAR
            n.note = f"全仓最纯净的黄金核心（{n.files} 文件 · {n.loc:,} 行），被 {n.in_degree} 个模块稳稳依赖"
            n.ideal_note = n.note
        elif n.depth <= 1 and (n.test_funcs >= 4 or n.in_degree >= 4):
            n.status = NodeStatus.STAR if (n.test_funcs >= 8 or n.has_arch_guard) else NodeStatus.CLEAN
            n.ideal_status = n.status
            shield_txt = f"自带 {n.test_funcs} 组测试护盾" if n.test_funcs > 0 else "结构利落"
            n.note = f"内圈中坚模块（{n.files} 文件 · {n.loc:,} 行），{shield_txt}，节奏舒展"
            n.ideal_note = n.note
        elif n.loc <= 2500 and n.out_degree <= 5 and n.in_degree <= 4:
            n.status = NodeStatus.SATELLITE
            n.ideal_status = NodeStatus.SATELLITE
            n.note = f"{n.loc:,} 行精致小模块，职责单一、边界清澈"
            n.ideal_note = n.note
        else:
            n.status = NodeStatus.CLEAN
            n.ideal_status = NodeStatus.CLEAN
            n.note = f"{n.files} 文件 · {n.loc:,} 行，比例匀称、发光稳定"
            n.ideal_note = n.note

    hotspots.sort(key=lambda h: -h.severity)
    shield_ratio = shielded_loc / total_loc if prod_nodes else 0.0
    return hotspots[:6], shield_ratio


def _classify_edges(nodes: List[ModuleNode], edges: List[DepEdge]) -> None:
    by_id: Dict[str, ModuleNode] = {n.id: n for n in nodes}
    for e in edges:
        src = by_id.get(e.source)
        dst = by_id.get(e.target)
        if not src or not dst:
            continue
        if src.in_cycle and dst.in_cycle:
            e.kind = EdgeKind.CYCLE
        elif src.status == NodeStatus.ANOMALY or dst.status == NodeStatus.ANOMALY:
            e.kind = EdgeKind.ANOMALY
        elif src.status == NodeStatus.GIANT:
            e.kind = EdgeKind.GIANT
        else:
            e.kind = EdgeKind.CLEAN


def compute_beauty_score(graph: GraphResult) -> Tuple[BeautyScore, List[HotspotSummary], float]:
    """Compute transparent 5-dimension BeautyScore (0-100) and hotspots."""
    hotspots, shield_ratio = _classify_nodes(graph)
    _classify_edges(graph.nodes, graph.edges)

    prod_nodes = [n for n in graph.nodes if not n.is_debris]
    if not prod_nodes:
        grade, zh, en = grade_for_score(60)
        return (
            BeautyScore(
                total=60,
                ideal_total=85,
                grade=grade,
                grade_label=zh,
                grade_label_en=en,
                ideal_grade_label="中上偏优",
                headline="未检测到足够的主源码模块",
                ideal_headline="补充清晰模块化代码后将呈现完整形态",
                verdict="当前目录源码较少，无法构成完整星系结构。",
                ideal_verdict="模块化组织后将呈现出匀称秩序。",
                dimensions=[],
            ),
            [],
            0.0,
        )

    total_loc = max(1, sum(n.loc for n in prod_nodes))
    total_files = max(1, sum(n.files for n in prod_nodes))
    n_mods = len(prod_nodes)

    # 1. Order & Acyclicity (25 pts)
    cycle_nodes = sum(1 for n in prod_nodes if n.in_cycle)
    max_fanout = max((n.out_degree for n in prod_nodes), default=0)
    high_fanout_mods = sum(1 for n in prod_nodes if n.out_degree >= 12)
    order_pts = 25.0
    order_pts -= min(19.0, len(graph.cycles) * 6.5 + cycle_nodes * 1.5)
    if max_fanout > 12:
        order_pts -= min(5.0, (max_fanout - 12) * 0.25 + high_fanout_mods * 0.8)
    order_pts = max(0.0, min(25.0, order_pts))
    order_summary = (
        "零循环依赖，整体单向顺滑"
        if not graph.cycles and max_fanout <= 12
        else (
            f"发现 {len(graph.cycles)} 处循环依赖死结"
            if graph.cycles
            else f"零循环依赖，但个别节点向外拉扯高达 {max_fanout} 条线"
        )
    )

    # 2. Balance & Modularity (25 pts)
    max_mod_share = max(n.loc for n in prod_nodes) / total_loc
    giants = [n for n in prod_nodes if n.status == NodeStatus.GIANT]
    anomalies = [n for n in prod_nodes if n.status == NodeStatus.ANOMALY]
    max_file_loc = max((n.max_file_loc for n in prod_nodes), default=0)
    max_type_methods = max((n.max_type_methods for n in prod_nodes), default=0)
    oversized_total = sum(n.oversized_files for n in prod_nodes)

    balance_pts = 25.0
    if n_mods >= 4 and max_mod_share > 0.30:
        balance_pts -= min(5.5, (max_mod_share - 0.30) * 14.0)
    balance_pts -= min(9.5, len(giants) * 3.0 + len(anomalies) * 2.4)
    if max_file_loc > 900:
        balance_pts -= min(4.0, (max_file_loc - 900) / 520.0)
    if max_type_methods > 100:
        balance_pts -= min(3.0, (max_type_methods - 100) / 140.0)
    balance_pts -= min(3.0, (oversized_total / total_files) * 5.0)
    balance_pts = max(0.0, min(25.0, balance_pts))
    balance_summary = (
        "模块大小匀称，无明显臃肿巨块"
        if balance_pts >= 21
        else f"存在 {len(giants) + len(anomalies)} 处明显偏胖或超长单文件（最胖 {max_file_loc:,} 行）"
    )

    # 3. Protection & Guardrails (20 pts)
    shield_pts = shield_ratio * 16.5
    if graph.has_arch_guard:
        shield_pts += 3.5
    elif graph.test_funcs >= max(5, n_mods):
        shield_pts += 2.0
    unshielded_big = sum(
        1 for n in prod_nodes if n.loc >= 2500 and n.test_files == 0 and n.test_funcs == 0
    )
    shield_pts -= min(6.0, unshielded_big * 2.2)
    shield_pts = max(0.0, min(20.0, shield_pts))
    shield_summary = (
        f"核心护盾覆盖 {int(round(shield_ratio * 100))}%"
        + (" + 自动边界门禁" if graph.has_arch_guard else "")
    )

    # 4. Purity & Hygiene (15 pts)
    kloc_total = max(1.0, total_loc / 1000.0)
    silent_rate = sum(n.silent_errors for n in prod_nodes) / kloc_total
    escape_rate = sum(n.escape_hatches for n in prod_nodes) / kloc_total
    panic_rate = sum(n.panic_calls for n in prod_nodes) / kloc_total
    debris_count = sum(1 for n in graph.nodes if n.is_debris)

    purity_pts = 15.0
    purity_pts -= min(6.0, max(0.0, silent_rate - 1.5) * 0.45)
    purity_pts -= min(5.0, max(0.0, escape_rate - 2.0) * 0.35)
    purity_pts -= min(2.5, panic_rate * 0.8)
    purity_pts -= min(2.0, debris_count * 0.35)
    purity_pts = max(0.0, min(15.0, purity_pts))
    purity_summary = (
        "代码纯净利落，极少吞异常或残留杂物"
        if purity_pts >= 12.5
        else "存在一定比例忽略错误、逃生舱或外围实验残片"
    )

    # 5. Core Cohesion & Layering (15 pts)
    core = next((n for n in prod_nodes if n.id == graph.core_id), prod_nodes[0])
    cohesion_pts = 15.0
    if n_mods == 1 and total_loc > 800:
        cohesion_pts -= 8.0
    elif n_mods <= 2 and total_loc > 2500:
        cohesion_pts -= 5.0
    if core.out_degree > 0 and n_mods >= 3:
        cohesion_pts -= min(5.0, core.out_degree * 1.4)
    if core.in_degree == 0 and n_mods >= 4:
        cohesion_pts -= 3.5
    avg_file_loc = total_loc / total_files
    if avg_file_loc < 32 and total_files >= 25:
        cohesion_pts -= 4.0  # Russian-doll over-fragmentation
    cohesion_pts = max(0.0, min(15.0, cohesion_pts))
    cohesion_summary = (
        f"中心内核 {core.id} 清晰稳固，分层节奏自然"
        if cohesion_pts >= 12.5
        else "中心内核边界略显模糊或分层不够舒展"
    )

    dimensions = [
        ScoreDimension("order", "秩序度", round(order_pts, 1), 25.0, order_summary),
        ScoreDimension("balance", "匀称度", round(balance_pts, 1), 25.0, balance_summary),
        ScoreDimension("shield", "护盾度", round(shield_pts, 1), 20.0, shield_summary),
        ScoreDimension("purity", "纯净度", round(purity_pts, 1), 15.0, purity_summary),
        ScoreDimension("cohesion", "层次感", round(cohesion_pts, 1), 15.0, cohesion_summary),
    ]

    total = int(round(sum(d.score for d in dimensions)))
    total = max(5, min(100, total))

    # Simulated ideal score after fixing visible hotspots
    recoverable = 0.0
    if hotspots:
        recoverable += min(16.0, len(giants) * 5.0 + len(anomalies) * 4.5 + len(graph.cycles) * 6.0)
        recoverable += min(5.0, (1.0 - shield_ratio) * 6.0)
        recoverable += min(3.0, debris_count * 0.6)
    ideal_total = max(total, min(97, int(round(total + recoverable))))
    if total < 92 and hotspots:
        ideal_total = max(ideal_total, min(96, total + 8))

    grade, zh_label, en_label = grade_for_score(total)
    _, ideal_zh, _ = grade_for_score(ideal_total)

    severe_cnt = sum(1 for n in prod_nodes if n.status in {NodeStatus.GIANT, NodeStatus.ANOMALY, NodeStatus.CYCLE})
    if total >= 90:
        headline = "全仓秩序井然、比例匀称，呈现教科书级的对称美感"
        verdict = "几乎挑不出视觉硬伤：核心纯净、分层舒展、护盾在线，是一份能长期演进的高水平工程。"
    elif total >= 75:
        if severe_cnt > 0:
            headline = f"中心骨架相当优雅，但外围悬着 {severe_cnt} 处把画面拉偏的失衡巨物"
            verdict = f"底子很好、主干清爽；只需给最扎眼的 {severe_cnt} 处胖块/电弧点瘦身，立刻就能跃升顶级。"
        else:
            headline = "整体布局舒展克制，局部补齐测试护盾与精简后即可臻于完美"
            verdict = "已经明显超越常规 AI 工程，再修剪几处偏重模块就能达到 90+ 璀璨级。"
    elif total >= 60:
        headline = f"轮廓已成型，但 {max(1, severe_cnt)} 处膨胀或拉扯正在破坏整体对称"
        verdict = "局部功能完整，但重心开始倾斜；建议趁早给红/橙失衡点拆分瘦身，避免继续腐化。"
    else:
        headline = "连线纠缠、重心失衡明显，结构正在快速滑向混乱"
        verdict = "视觉上的缠绕与肿块直接对应高维护风险：先解循环死结、再拆超重巨块，别再往上硬堆新功能。"

    ideal_headline = (
        "所有失衡巨物拆散归位并点亮护盾后，整个结构瞬间恢复黄金秩序"
        if severe_cnt > 0
        else "已接近理想终态，继续保持自动门禁即可长期稳态演进"
    )
    ideal_verdict = (
        f"当前已稳定在 {total} 分顶级秩序状态，保持自动架构门禁即可持续演进。"
        if ideal_total <= total
        else f"按亮点提示逐个拆瘦补盾后，工程美感预计可从 {total} 分跃升至 {ideal_total} 分。"
    )

    axiomatic = compute_axiomatic_metrics(
        dimensions=dimensions,
        cycle_count=len(graph.cycles),
        max_fanout=max_fanout,
    )

    beauty = BeautyScore(
        total=total,
        ideal_total=ideal_total,
        grade=grade,
        grade_label=zh_label,
        grade_label_en=en_label,
        ideal_grade_label=ideal_zh,
        headline=headline,
        ideal_headline=ideal_headline,
        verdict=verdict,
        ideal_verdict=ideal_verdict,
        dimensions=dimensions,
        axiomatic=axiomatic,
    )
    return beauty, hotspots, shield_ratio

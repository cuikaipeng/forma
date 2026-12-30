"""Crisp terminal formatters for forma scan, inspect, themes, and diff outputs."""

from __future__ import annotations

from typing import List

from forma.model import DiffReport, FormaReport
from forma.themes import ThemeInfo


def _bar(value: float, maximum: float, width: int = 16) -> str:
    ratio = max(0.0, min(1.0, value / max(1.0, maximum)))
    filled = int(round(ratio * width))
    return "█" * filled + "░" * (width - filled)


def format_report_summary(report: FormaReport, html_path: str = "", theme_name: str = "") -> str:
    """Format a concise, scannable plain-language report for terminal output."""
    s = report.summary
    sc = report.score
    langs = ", ".join(f"{k}({v:,})" for k, v in list(s.languages.items())[:4]) or "unknown"

    lines: List[str] = [
        f"forma · {s.repo_name}",
        f"  美感评分 : {sc.total}/100 ({sc.grade_label} · {sc.grade_label_en})  → 瘦身潜力: {sc.ideal_total}/100",
    ]
    if sc.axiomatic:
        ax = sc.axiomatic
        lines.append(
            f"  公理双轴 : 独立性(Independence) {ax.independence}/100  ·  信息纯度(Information) {ax.information_quality}/100"
        )
    lines.extend(
        [
            f"  形态速览 : {s.displayed_modules} 模块 · {s.edge_count} 连线 · {s.cycle_count} 循环死结 · {s.prod_loc:,} 行 ({langs})",
            f"  护盾状态 : 测试覆盖 {int(round(s.shield_ratio * 100))}% ({s.test_funcs} 测试)"
            + (" · 已开启架构门禁" if s.has_arch_guard else ""),
            f"  直觉结论 : {sc.headline}",
        ]
    )

    if sc.dimensions:
        lines.append("")
        lines.append("  五维拆解 :")
        for d in sc.dimensions:
            lines.append(f"    {d.label:<4s} {_bar(d.score, d.max_score)}  {d.score:4.1f}/{d.max_score:<4.0f}  {d.summary}")

    if report.hotspots:
        lines.append("")
        lines.append("  最影响颜值的失衡点 :")
        for idx, h in enumerate(report.hotspots[:4], 1):
            lines.append(f"    {idx}. [{h.status}] {h.module_id} — {h.reason}")
            lines.append(f"       建议: {h.suggestion}")
    else:
        lines.append("")
        lines.append("  失衡点   : 无明显红/橙失衡点，保持当前洁净度即可！")

    if report.timeline:
        lines.append("")
        lines.append(f"  演化轨迹 : 已采样 {len(report.timeline)} 个 Git 关键节点")
        for idx, frame in enumerate(report.timeline):
            tag = "LIVE" if idx == len(report.timeline) - 1 else frame.short_sha
            lines.append(
                f"    [{tag:<8s}] {frame.date:<10s}  {frame.score:3d}分 "
                f"(独立{frame.independence:2d}/纯度{frame.information_quality:2d}) "
                f"· {frame.displayed_modules:2d}模块 · {frame.cycles}环 · {frame.prod_loc:7,d}行  {frame.message[:36]}"
            )

    if html_path:
        lines.append("")
        lines.append(f"  3D 视图  : {html_path} (theme={theme_name})")

    return "\n".join(lines)


def format_diff_summary(diff: DiffReport) -> str:
    """Format before/after snapshot diff summary."""
    sign = "+" if diff.score_delta > 0 else ""
    lines: List[str] = [
        f"forma diff · {diff.repo_name}",
        f"  评分变化 : {diff.before_score} → {diff.after_score} ({sign}{diff.score_delta})",
        f"  循环死结 : {diff.before_cycles} → {diff.after_cycles} ({diff.cycle_delta:+d})",
        f"  失衡热点 : {diff.before_hotspots} → {diff.after_hotspots}",
        f"  结论     : {diff.verdict}",
    ]
    if diff.changes:
        lines.append("")
        lines.append("  模块变化 :")
        for c in diff.changes[:12]:
            lines.append(f"    [{c.change_type:8s}] {c.module_id} — {c.detail}")
    return "\n".join(lines)


def format_themes_list(themes: List[ThemeInfo]) -> str:
    lines = ["forma 可用 3D 画风 (themes):"]
    for t in themes:
        lines.append(f"  - {t.name:<10s} {t.title_zh} ({t.title})")
        lines.append(f"               {t.description}")
    return "\n".join(lines)

"""测评报告格式化输出。"""

from __future__ import annotations

from .commentary import CommentarySection, PitcherCommentary
from .models import EvaluationReport

STAT_LABELS = {
    "ip": "局数 IP",
    "k9": "K/9",
    "bb9": "BB/9",
    "hr9": "HR/9",
    "k_bb": "K/BB",
    "era": "ERA",
    "whip": "WHIP",
    "fip": "FIP",
    "k_pct": "K%",
    "bb_pct": "BB%",
    "k_bb_pct": "K-BB%",
    "era_fip_gap": "ERA - FIP",
}


def _format_section(sec: CommentarySection) -> list[str]:
    lines = [
        f"  ▌ {sec.title}：{sec.verdict}",
        f"    {sec.summary}",
    ]
    for p in sec.paragraphs:
        lines.append(f"    {p}")
    for h in sec.highlights:
        lines.append(f"    · {h}")
    return lines


def format_report(report: EvaluationReport) -> str:
    lines: list[str] = []
    sep = "=" * 56

    lines.append(sep)
    lines.append(f"  投手测评报告 — {report.pitcher_name}")
    lines.append(sep)
    lines.append("")
    lines.append(f"  综合评分: {report.overall_score}/100  ({report.overall_grade})")
    lines.append(f"  水平定位: {report.level_label}")
    lines.append(f"  近五场状态: {report.status_label}")
    lines.append("")

    if report.commentary:
        c = report.commentary
        lines.append("-" * 56)
        lines.append("  文字测评")
        lines.append("-" * 56)
        lines.append(f"  {c.overview}")
        lines.append("")
        for sec in (c.current_season, c.season_comparison, c.last5_trend):
            if sec:
                lines.extend(_format_section(sec))
                lines.append("")
        if c.conclusion:
            lines.append(f"  {c.conclusion}")
            lines.append("")

    if report.season_comparison:
        sc = report.season_comparison
        lines.append("-" * 56)
        lines.append("  赛季数据对比")
        lines.append("-" * 56)
        for key in ("era", "fip", "whip", "k9", "bb9"):
            if key in sc.deltas:
                label = STAT_LABELS.get(key, key)
                lines.append(
                    f"    {label:8}  本 {sc.current_rates[key]}  |  "
                    f"上 {sc.last_rates[key]}  |  差 {sc.deltas[key]:+.2f}"
                )
        lines.append("")

    lines.append("-" * 56)
    lines.append("  综合指标（评分用）")
    lines.append("-" * 56)
    for key, label in STAT_LABELS.items():
        if key in report.derived_stats and key != "evaluation_basis":
            lines.append(f"    {label:12} {report.derived_stats[key]}")
    lines.append("")

    lines.append("-" * 56)
    lines.append("  维度分析")
    lines.append("-" * 56)
    for dim in report.dimensions:
        bar = _bar(dim.score)
        lines.append(f"  [{dim.grade}] {dim.name}")
        lines.append(f"       {bar} {dim.score:.0f}分")
        lines.append(f"       {dim.summary}")
        lines.append("")

    if report.warnings:
        lines.append("-" * 56)
        lines.append("  注意事项")
        lines.append("-" * 56)
        for w in report.warnings:
            lines.append(f"  ! {w}")
        lines.append("")

    lines.append(sep)
    return "\n".join(lines)


def _bar(score: float, width: int = 20) -> str:
    filled = int(round(score / 100 * width))
    filled = max(0, min(width, filled))
    return "[" + "#" * filled + "-" * (width - filled) + "]"

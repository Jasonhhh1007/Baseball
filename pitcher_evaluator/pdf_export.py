"""测评报告 PDF 导出。"""

from __future__ import annotations

import io
import re
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .commentary import CommentarySection, PitcherCommentary
from .models import EvaluationReport
from .report import STAT_LABELS

# Windows 常见中文字体路径
_FONT_CANDIDATES = [
    Path(r"C:\Windows\Fonts\msyh.ttc"),
    Path(r"C:\Windows\Fonts\msyhbd.ttc"),
    Path(r"C:\Windows\Fonts\simhei.ttf"),
    Path(r"C:\Windows\Fonts\simsun.ttc"),
    Path("/System/Library/Fonts/PingFang.ttc"),
    Path("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"),
]

_FONT_NAME = "ReportCN"
_font_registered = False


def _register_chinese_font() -> str:
    global _font_registered
    if _font_registered:
        return _FONT_NAME

    for path in _FONT_CANDIDATES:
        if path.is_file():
            try:
                kw = {"subfontIndex": 0} if path.suffix.lower() == ".ttc" else {}
                pdfmetrics.registerFont(TTFont(_FONT_NAME, str(path), **kw))
                _font_registered = True
                return _FONT_NAME
            except Exception:
                continue

    # 无法加载中文时仍注册 Helvetica 别名，避免崩溃（中文可能显示为方框）
    _font_registered = True
    return "Helvetica"


def _safe_filename(name: str) -> str:
    s = re.sub(r'[<>:"/\\|?*]', "_", name.strip())
    return s[:80] or "pitcher_report"


def _escape(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _build_styles(font: str) -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "Title",
            fontName=font,
            fontSize=18,
            leading=24,
            textColor=colors.HexColor("#1a472a"),
            spaceAfter=6,
        ),
        "subtitle": ParagraphStyle(
            "Subtitle",
            fontName=font,
            fontSize=9,
            leading=12,
            textColor=colors.grey,
        ),
        "h2": ParagraphStyle(
            "H2",
            fontName=font,
            fontSize=12,
            leading=16,
            textColor=colors.HexColor("#2d6a4f"),
            spaceBefore=10,
            spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "Body",
            fontName=font,
            fontSize=9,
            leading=14,
            alignment=TA_LEFT,
        ),
        "verdict": ParagraphStyle(
            "Verdict",
            fontName=font,
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#1b4332"),
            backColor=colors.HexColor("#d8f3dc"),
            borderPadding=4,
            spaceAfter=4,
        ),
        "bullet": ParagraphStyle(
            "Bullet",
            fontName=font,
            fontSize=8,
            leading=12,
            leftIndent=12,
            textColor=colors.HexColor("#495057"),
        ),
        "warn": ParagraphStyle(
            "Warn",
            fontName=font,
            fontSize=8,
            leading=12,
            textColor=colors.HexColor("#9b2226"),
        ),
    }


def _section_block(sec: CommentarySection, styles: dict) -> list:
    story: list = []
    story.append(
        Paragraph(
            f"<b>{_escape(sec.title)}</b> — {_escape(sec.verdict)}",
            styles["h2"],
        )
    )
    story.append(Paragraph(_escape(sec.summary), styles["body"]))
    for p in sec.paragraphs:
        story.append(Paragraph(_escape(p), styles["body"]))
    for h in sec.highlights:
        story.append(Paragraph(f"• {_escape(h)}", styles["bullet"]))
    story.append(Spacer(1, 4 * mm))
    return story


def _commentary_block(c: PitcherCommentary, styles: dict) -> list:
    story: list = []
    story.append(Paragraph("文字测评", styles["h2"]))
    story.append(Paragraph(_escape(c.overview), styles["body"]))
    story.append(Spacer(1, 3 * mm))
    for sec in (c.current_season, c.season_comparison, c.last5_trend):
        if sec:
            story.extend(_section_block(sec, styles))
    if c.conclusion:
        story.append(Paragraph(f"<b>综合建议</b>：{_escape(c.conclusion)}", styles["verdict"]))
    return story


def _summary_table(report: EvaluationReport, font: str) -> Table:
    data = [
        ["综合评分", f"{report.overall_score} / 100 ({report.overall_grade})"],
        ["水平定位", report.level_label],
        ["近五场状态", report.status_label],
    ]
    basis = report.derived_stats.get("evaluation_basis")
    if basis:
        data.append(["评分依据", str(basis)])

    t = Table(data, colWidths=[35 * mm, 130 * mm])
    t.setStyle(
        TableStyle(
            [
                ("FONT", (0, 0), (-1, -1), font, 9),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#e9ecef")),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#495057")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#dee2e6")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return t


def _season_compare_table(report: EvaluationReport, font: str) -> Table | None:
    sc = report.season_comparison
    if not sc:
        return None

    header = ["指标", "本赛季", "上赛季", "差值"]
    rows = [header]
    for key in ("era", "fip", "whip", "k9", "bb9", "hr9", "k_bb"):
        if key not in sc.deltas:
            continue
        rows.append(
            [
                STAT_LABELS.get(key, key),
                str(sc.current_rates[key]),
                str(sc.last_rates[key]),
                f"{sc.deltas[key]:+.2f}",
            ]
        )

    hint = (
        f"本赛季 {sc.games_current} 场（权重 {int(sc.weight_current * 100)}%）· "
        f"上赛季 {sc.games_last} 场（权重 {int(sc.weight_last * 100)}%）"
    )
    t = Table(rows, colWidths=[28 * mm, 32 * mm, 32 * mm, 28 * mm])
    t.setStyle(
        TableStyle(
            [
                ("FONT", (0, 0), (-1, -1), font, 8),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2d6a4f")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("ALIGN", (1, 1), (-1, -1), "CENTER"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#ced4da")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8f9fa")]),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return t


def _dimensions_table(report: EvaluationReport, font: str) -> Table:
    rows = [["维度", "等级", "得分", "说明"]]
    for d in report.dimensions:
        rows.append([d.name, d.grade, f"{d.score:.0f}", d.summary])

    t = Table(rows, colWidths=[42 * mm, 14 * mm, 14 * mm, 95 * mm])
    t.setStyle(
        TableStyle(
            [
                ("FONT", (0, 0), (-1, -1), font, 8),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#40916c")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#ced4da")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return t


def export_report_pdf(report: EvaluationReport) -> bytes:
    """生成 PDF 字节流。"""
    font = _register_chinese_font()
    styles = _build_styles(font)
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"投手测评 - {report.pitcher_name}",
    )

    story: list = []

    story.append(Paragraph("棒球投手测评报告", styles["title"]))
    story.append(
        Paragraph(
            f"投手：{_escape(report.pitcher_name)}　　"
            f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}",
            styles["subtitle"],
        )
    )
    story.append(Spacer(1, 6 * mm))
    story.append(_summary_table(report, font))
    story.append(Spacer(1, 6 * mm))

    if report.commentary:
        story.extend(_commentary_block(report.commentary, styles))

    sc_table = _season_compare_table(report, font)
    if sc_table:
        story.append(Paragraph("赛季数据对比", styles["h2"]))
        if report.season_comparison:
            sc = report.season_comparison
            story.append(
                Paragraph(
                    _escape(
                        f"本赛季 {sc.games_current} 场 / 上赛季 {sc.games_last} 场 · "
                        f"加权 {int(sc.weight_current * 100)}% / {int(sc.weight_last * 100)}%"
                    ),
                    styles["bullet"],
                )
            )
        story.append(sc_table)
        story.append(Spacer(1, 4 * mm))

    if report.last5_stats:
        story.append(Paragraph("近五场指标", styles["h2"]))
        l5 = report.last5_stats
        parts = []
        for key in ("ip", "era", "k9", "bb9", "whip", "fip"):
            if key in l5:
                parts.append(f"{STAT_LABELS.get(key, key)} {l5[key]}")
        story.append(Paragraph(_escape(" · ".join(parts)), styles["body"]))
        story.append(Spacer(1, 4 * mm))

    story.append(Paragraph("维度分析", styles["h2"]))
    story.append(_dimensions_table(report, font))
    story.append(Spacer(1, 4 * mm))

    if report.warnings:
        story.append(Paragraph("注意事项", styles["h2"]))
        for w in report.warnings:
            story.append(Paragraph(f"! {_escape(w)}", styles["warn"]))

    doc.build(story)
    return buffer.getvalue()


def pdf_filename(report: EvaluationReport) -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M")
    return f"投手测评_{_safe_filename(report.pitcher_name)}_{ts}.pdf"

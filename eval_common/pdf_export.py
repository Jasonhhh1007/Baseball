"""通用 PDF 导出（投手/击球员/守备员）。"""

from __future__ import annotations

import io
import re
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .models import EvaluationReport, PitcherCommentary

_FONT_CANDIDATES = [
    Path(r"C:\Windows\Fonts\msyh.ttc"),
    Path(r"C:\Windows\Fonts\simhei.ttf"),
]
_FONT = "ReportCN"
_registered = False


def _font() -> str:
    global _registered
    if _registered:
        return _FONT
    for p in _FONT_CANDIDATES:
        if p.is_file():
            try:
                kw = {"subfontIndex": 0} if p.suffix.lower() == ".ttc" else {}
                pdfmetrics.registerFont(TTFont(_FONT, str(p), **kw))
                _registered = True
                return _FONT
            except Exception:
                pass
    _registered = True
    return "Helvetica"


def _esc(t: str) -> str:
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def export_evaluation_pdf(
    report: EvaluationReport,
    *,
    title: str,
    stat_labels: dict[str, str],
    stat_order: tuple[str, ...],
    compare_keys: tuple[str, ...],
) -> bytes:
    font = _font()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm)
    story: list = []

    def P(text, size=9, color=None, space=6):
        return Paragraph(
            _esc(text),
            ParagraphStyle("x", fontName=font, fontSize=size, leading=size + 4, textColor=color or colors.black, spaceAfter=space),
        )

    story.append(P(title, size=16, color=colors.HexColor("#1a472a"), space=4))
    pname = getattr(report, "player_name", None) or getattr(report, "pitcher_name", "未知")
    story.append(P(f"{pname}　{datetime.now():%Y-%m-%d %H:%M}", size=8, color=colors.grey, space=8))

    summary = [
        ["综合评分", f"{report.overall_score} ({report.overall_grade})"],
        ["定位", report.level_label],
        ["近五场", report.status_label],
    ]
    t = Table(summary, colWidths=[35 * mm, 130 * mm])
    t.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), font, 9), ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey)]))
    story.append(t)
    story.append(Spacer(1, 5 * mm))

    c = report.commentary
    if c:
        story.append(P("文字测评", size=11, color=colors.HexColor("#2d6a4f")))
        story.append(P(c.overview, space=4))
        for sec in (c.current_season, c.season_comparison, c.last5_trend):
            if sec:
                story.append(P(f"{sec.title}：{sec.verdict}", size=10, space=3))
                for p in sec.paragraphs:
                    story.append(P(p, size=8, space=2))
        if c.conclusion:
            story.append(P(c.conclusion, size=8, color=colors.HexColor("#b8860b")))

    if report.season_comparison:
        sc = report.season_comparison
        rows = [["指标", "本赛季", "上赛季", "差值"]]
        for key in compare_keys:
            if key in sc.deltas:
                rows.append([
                    stat_labels.get(key, key),
                    str(sc.current_rates.get(key, "")),
                    str(sc.last_rates.get(key, "")),
                    f"{sc.deltas[key]:+.3f}",
                ])
        tb = Table(rows, colWidths=[30 * mm, 35 * mm, 35 * mm, 30 * mm])
        tb.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), font, 8), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2d6a4f")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white)]))
        story.append(Spacer(1, 3 * mm))
        story.append(P("赛季对比", size=10))
        story.append(tb)

    story.append(Spacer(1, 3 * mm))
    story.append(P("维度分析", size=10))
    dim_rows = [["维度", "等级", "分", "说明"]]
    for d in report.dimensions:
        dim_rows.append([d.name, d.grade, f"{d.score:.0f}", d.summary[:60]])
    dt = Table(dim_rows, colWidths=[40 * mm, 12 * mm, 12 * mm, 95 * mm])
    dt.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), font, 7), ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey)]))
    story.append(dt)

    doc.build(story)
    return buf.getvalue()


def pdf_filename(report: EvaluationReport, role_cn: str) -> str:
    pname = getattr(report, "player_name", None) or getattr(report, "pitcher_name", "球员")
    safe = re.sub(r'[<>:"/\\|?*]', "_", pname.strip())[:60]
    return f"{role_cn}测评_{safe}_{datetime.now():%Y%m%d_%H%M}.pdf"

"""守备员 JSON 序列化。"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from eval_common.models import EvaluationReport, PitcherCommentary

from .models import FielderInput, FielderSeasonStats, FielderStatsBlock


def report_to_dict(report: EvaluationReport) -> dict[str, Any]:
    result = {
        "role": "fielder",
        "player_name": report.player_name,
        "pitcher_name": report.player_name,
        "overall_score": report.overall_score,
        "overall_grade": report.overall_grade,
        "level_label": report.level_label,
        "status_label": report.status_label,
        "dimensions": [asdict(d) for d in report.dimensions],
        "derived_stats": report.derived_stats,
        "insights": report.insights,
        "warnings": report.warnings,
        "commentary": _c_dict(report.commentary),
    }
    if report.season_comparison:
        sc = report.season_comparison
        result["season_comparison"] = {
            "games_current": sc.games_current,
            "games_last": sc.games_last,
            "weight_current_pct": int(sc.weight_current * 100),
            "weight_last_pct": int(sc.weight_last * 100),
            "current_rates": sc.current_rates,
            "last_rates": sc.last_rates,
            "deltas": sc.deltas,
            "summary": sc.summary,
        }
    if report.last5_stats:
        result["last5_stats"] = report.last5_stats
    return result


def _c_dict(c: PitcherCommentary | None):
    if not c:
        return None
    return {
        "overview": c.overview,
        "conclusion": c.conclusion,
        "current_season": asdict(c.current_season) if c.current_season else None,
        "season_comparison": asdict(c.season_comparison) if c.season_comparison else None,
        "last5_trend": asdict(c.last5_trend) if c.last5_trend else None,
    }


def _opt_float(data, key):
    v = data.get(key)
    return float(v) if v not in (None, "") else None


def _parse_block(data: dict, prefix: str = "") -> FielderStatsBlock | None:
    def k(n):
        return f"{prefix}_{n}" if prefix else n

    po = data.get(k("po"))
    a = data.get(k("a"))
    inn = data.get(k("inn"))
    if po in (None, "") and a in (None, "") and inn in (None, ""):
        return None
    return FielderStatsBlock(
        inn=float(inn or 0),
        po=int(po or 0),
        a=int(a or 0),
        e=int(data.get(k("e")) or 0),
        dp=int(data.get(k("dp")) or 0),
        position=str(data.get(k("position")) or data.get(k("pos")) or ""),
        drs=_opt_float(data, k("drs")),
        oaa=_opt_float(data, k("oaa")),
        fpct=_opt_float(data, k("fpct")),
    )


def _parse_nested(data: dict) -> FielderSeasonStats | None:
    b = _parse_block(data)
    if not b and not data.get("inn"):
        return None
    if not b:
        b = FielderStatsBlock(inn=float(data.get("inn") or 0))
    return FielderSeasonStats(
        games=int(data.get("games") or 0),
        **{f: getattr(b, f) for f in b.__dataclass_fields__},
    )


def fielder_from_dict(data: dict[str, Any]) -> FielderInput:
    name = str(data.get("name") or "未知守备员").strip()

    current = _parse_nested(data["current"]) if isinstance(data.get("current"), dict) else None
    if current is None:
        b = _parse_block(data, "curr")
        if b:
            current = FielderSeasonStats(games=int(data.get("curr_games") or 0), **{
                f: getattr(b, f) for f in b.__dataclass_fields__
            })

    last = _parse_nested(data["last"]) if isinstance(data.get("last"), dict) else None
    if last is None:
        b = _parse_block(data, "last")
        if b:
            last = FielderSeasonStats(games=int(data.get("last_games") or 0), **{
                f: getattr(b, f) for f in b.__dataclass_fields__
            })

    last5 = _parse_block(data["last5"]) if isinstance(data.get("last5"), dict) else _parse_block(data, "last5")

    return FielderInput(name=name, current=current, last=last, last5=last5)

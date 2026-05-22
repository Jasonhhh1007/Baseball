"""击球员 JSON 序列化。"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from eval_common.models import EvaluationReport, PitcherCommentary

from .models import BatterInput, BatterSeasonStats, BatterStatsBlock


def report_to_dict(report: EvaluationReport) -> dict[str, Any]:
    result = {
        "role": "batter",
        "pitcher_name": report.player_name,
        "player_name": report.player_name,
        "overall_score": report.overall_score,
        "overall_grade": report.overall_grade,
        "level_label": report.level_label,
        "status_label": report.status_label,
        "dimensions": [asdict(d) for d in report.dimensions],
        "derived_stats": report.derived_stats,
        "insights": report.insights,
        "warnings": report.warnings,
        "commentary": _commentary_dict(report.commentary),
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


def _commentary_dict(c: PitcherCommentary | None):
    if not c:
        return None
    return {
        "overview": c.overview,
        "conclusion": c.conclusion,
        "current_season": asdict(c.current_season) if c.current_season else None,
        "season_comparison": asdict(c.season_comparison) if c.season_comparison else None,
        "last5_trend": asdict(c.last5_trend) if c.last5_trend else None,
    }


def _opt_int(data, key):
    v = data.get(key)
    return int(v) if v not in (None, "") else None


def _opt_float(data, key):
    v = data.get(key)
    return float(v) if v not in (None, "") else None


def _parse_block(data: dict, prefix: str = "") -> BatterStatsBlock | None:
    def k(n):
        return f"{prefix}_{n}" if prefix else n

    pa = data.get(k("pa"))
    ab = data.get(k("ab"))
    if (pa is None or pa == "") and (ab is None or ab == ""):
        return None
    return BatterStatsBlock(
        pa=int(pa or 0) or int(ab or 0),
        ab=int(ab or pa or 0),
        h=int(data.get(k("h")) or 0),
        doubles=int(data.get(k("doubles")) or data.get(k("2b")) or 0),
        triples=int(data.get(k("triples")) or data.get(k("3b")) or 0),
        hr=int(data.get(k("hr")) or 0),
        bb=int(data.get(k("bb")) or 0),
        so=int(data.get(k("so")) or data.get(k("k")) or 0),
        hbp=int(data.get(k("hbp")) or 0),
        sf=int(data.get(k("sf")) or 0),
        rbi=int(data.get(k("rbi")) or 0),
        r=int(data.get(k("r")) or 0),
        sb=int(data.get(k("sb")) or 0),
        avg=_opt_float(data, k("avg")),
        obp=_opt_float(data, k("obp")),
        slg=_opt_float(data, k("slg")),
        ops=_opt_float(data, k("ops")),
    )


def _parse_season(data: dict) -> BatterSeasonStats | None:
    block = _parse_block(data) if "pa" in data or "ab" in data else None
    if block is None and isinstance(data.get("current"), dict):
        return _parse_season_nested(data["current"])
    if block is None:
        block = _parse_block(data, "curr")
    if block is None:
        return None
    return BatterSeasonStats(
        games=int(data.get("games") or data.get("curr_games") or 0),
        **{f: getattr(block, f) for f in block.__dataclass_fields__},
    )


def _parse_season_nested(data: dict) -> BatterSeasonStats | None:
    pa, ab = data.get("pa"), data.get("ab")
    if not pa and not ab:
        return None
    return BatterSeasonStats(
        games=int(data.get("games") or 0),
        pa=int(pa or 0),
        ab=int(ab or pa or 0),
        h=int(data.get("h") or 0),
        doubles=int(data.get("doubles") or data.get("2b") or 0),
        triples=int(data.get("triples") or data.get("3b") or 0),
        hr=int(data.get("hr") or 0),
        bb=int(data.get("bb") or 0),
        so=int(data.get("so") or 0),
        hbp=int(data.get("hbp") or 0),
        sf=int(data.get("sf") or 0),
        rbi=int(data.get("rbi") or 0),
        r=int(data.get("r") or 0),
        sb=int(data.get("sb") or 0),
        avg=_opt_float(data, "avg"),
        obp=_opt_float(data, "obp"),
        slg=_opt_float(data, "slg"),
        ops=_opt_float(data, "ops"),
    )


def batter_from_dict(data: dict[str, Any]) -> BatterInput:
    name = str(data.get("name") or "未知击球员").strip()

    current = None
    if isinstance(data.get("current"), dict):
        current = _parse_season_nested(data["current"])
    else:
        b = _parse_block(data, "curr")
        if b:
            current = BatterSeasonStats(games=int(data.get("curr_games") or 0), **{
                fld: getattr(b, fld) for fld in b.__dataclass_fields__
            })

    last = None
    if isinstance(data.get("last"), dict):
        last = _parse_season_nested(data["last"])
    else:
        b = _parse_block(data, "last")
        if b:
            last = BatterSeasonStats(games=int(data.get("last_games") or 0), **{
                fld: getattr(b, fld) for fld in b.__dataclass_fields__
            })

    last5 = None
    if isinstance(data.get("last5"), dict):
        last5 = _parse_block(data["last5"])
    else:
        last5 = _parse_block(data, "last5")

    return BatterInput(name=name, current=current, last=last, last5=last5)

"""报告与输入的 JSON 序列化。"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from .commentary import CommentarySection, PitcherCommentary
from .models import EvaluationReport, PitcherInput, SeasonStats, StatsBlock


def _section_to_dict(sec: CommentarySection | None) -> dict | None:
    if sec is None:
        return None
    return asdict(sec)


def _commentary_to_dict(c: PitcherCommentary | None) -> dict | None:
    if c is None:
        return None
    return {
        "overview": c.overview,
        "conclusion": c.conclusion,
        "current_season": _section_to_dict(c.current_season),
        "season_comparison": _section_to_dict(c.season_comparison),
        "last5_trend": _section_to_dict(c.last5_trend),
    }


def report_to_dict(report: EvaluationReport) -> dict[str, Any]:
    result: dict[str, Any] = {
        "role": "pitcher",
        "pitcher_name": report.pitcher_name,
        "player_name": report.pitcher_name,
        "overall_score": report.overall_score,
        "overall_grade": report.overall_grade,
        "level_label": report.level_label,
        "status_label": report.status_label,
        "dimensions": [asdict(d) for d in report.dimensions],
        "derived_stats": report.derived_stats,
        "insights": report.insights,
        "warnings": report.warnings,
        "commentary": _commentary_to_dict(report.commentary),
    }
    if report.season_comparison:
        sc = report.season_comparison
        result["season_comparison"] = {
            "games_current": sc.games_current,
            "games_last": sc.games_last,
            "weight_current": sc.weight_current,
            "weight_last": sc.weight_last,
            "weight_current_pct": int(sc.weight_current * 100),
            "weight_last_pct": int(sc.weight_last * 100),
            "current_rates": sc.current_rates,
            "last_rates": sc.last_rates,
            "weighted_rates": sc.weighted_rates,
            "deltas": sc.deltas,
            "summary": sc.summary,
        }
    if report.last5_stats:
        result["last5_stats"] = report.last5_stats
    return result


def _opt_float(data: dict, key: str) -> float | None:
    v = data.get(key)
    if v is None or v == "":
        return None
    return float(v)


def _opt_int(data: dict, key: str) -> int | None:
    v = data.get(key)
    if v is None or v == "":
        return None
    return int(v)


def _key(prefix: str, name: str) -> str:
    return f"{prefix}_{name}" if prefix else name


def _parse_stats_block(data: dict[str, Any], prefix: str = "") -> StatsBlock | None:
    ip = data.get(_key(prefix, "ip"))
    if ip is None or ip == "" or float(ip) <= 0:
        return None

    return StatsBlock(
        ip=float(ip),
        k=int(data.get(_key(prefix, "k")) or 0),
        bb=int(data.get(_key(prefix, "bb")) or 0),
        h=int(data.get(_key(prefix, "h")) or 0),
        hr=int(data.get(_key(prefix, "hr")) or 0),
        er=_opt_int(data, _key(prefix, "er")),
        bf=_opt_int(data, _key(prefix, "bf")),
        era=_opt_float(data, _key(prefix, "era")),
        whip=_opt_float(data, _key(prefix, "whip")),
        fip=_opt_float(data, _key(prefix, "fip")),
    )


def _parse_season_from_dict(data: dict[str, Any]) -> SeasonStats | None:
    ip = data.get("ip")
    if ip is None or ip == "" or float(ip) <= 0:
        return None
    games = data.get("games", data.get("g", 0))
    return SeasonStats(
        games=int(games or 0),
        ip=float(ip),
        k=int(data.get("k") or 0),
        bb=int(data.get("bb") or 0),
        h=int(data.get("h") or 0),
        hr=int(data.get("hr") or 0),
        er=_opt_int(data, "er"),
        bf=_opt_int(data, "bf"),
        era=_opt_float(data, "era"),
        whip=_opt_float(data, "whip"),
        fip=_opt_float(data, "fip"),
    )


def pitcher_from_dict(data: dict[str, Any]) -> PitcherInput:
    name = str(data.get("name") or "未知投手").strip() or "未知投手"

    current = None
    if isinstance(data.get("current"), dict):
        current = _parse_season_from_dict(data["current"])
    else:
        block = _parse_stats_block(data, "curr")
        if block:
            current = SeasonStats(
                games=int(data.get("curr_games") or data.get("current_games") or 0),
                ip=block.ip,
                k=block.k,
                bb=block.bb,
                h=block.h,
                hr=block.hr,
                er=block.er,
                bf=block.bf,
                era=block.era,
                whip=block.whip,
                fip=block.fip,
            )

    last = None
    if isinstance(data.get("last"), dict):
        last = _parse_season_from_dict(data["last"])
    else:
        block = _parse_stats_block(data, "last")
        if block:
            last = SeasonStats(
                games=int(data.get("last_games") or 0),
                ip=block.ip,
                k=block.k,
                bb=block.bb,
                h=block.h,
                hr=block.hr,
                er=block.er,
                bf=block.bf,
                era=block.era,
                whip=block.whip,
                fip=block.fip,
            )

    last5 = None
    if isinstance(data.get("last5"), dict):
        last5 = _parse_stats_block(data["last5"])
    else:
        last5 = _parse_stats_block(data, "last5")

    if current is None and data.get("ip"):
        current = SeasonStats(
            games=int(data.get("curr_games") or data.get("games") or data.get("g") or 0),
            ip=float(data["ip"]),
            k=int(data.get("k") or 0),
            bb=int(data.get("bb") or 0),
            h=int(data.get("h") or 0),
            hr=int(data.get("hr") or 0),
            er=_opt_int(data, "er"),
            bf=_opt_int(data, "bf"),
            era=_opt_float(data, "era"),
            whip=_opt_float(data, "whip"),
            fip=_opt_float(data, "fip"),
        )

    if last5 is None and data.get("recent_ip"):
        last5 = StatsBlock(
            ip=float(data["recent_ip"]),
            k=int(data.get("recent_k") or 0),
            bb=int(data.get("recent_bb") or 0),
            h=int(data.get("recent_h") or 0),
            hr=int(data.get("recent_hr") or 0),
            era=_opt_float(data, "recent_era"),
        )

    return PitcherInput(name=name, current=current, last=last, last5=last5)

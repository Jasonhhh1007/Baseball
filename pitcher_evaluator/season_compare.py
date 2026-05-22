"""跨赛季场次加权对比。"""

from __future__ import annotations

from .models import SeasonComparison, SeasonStats, StatsBlock

RATE_KEYS = (
    "k9", "bb9", "hr9", "k_bb", "era", "whip", "fip",
    "k_pct", "bb_pct", "k_bb_pct", "era_fip_gap",
)

# 越低越好的指标（delta 为负表示本赛季改善）
LOWER_IS_BETTER = {"bb9", "hr9", "era", "whip", "fip", "bb_pct", "era_fip_gap"}


def compute_game_weights(games_current: int, games_last: int) -> tuple[float, float]:
    """
    按场次比例分配权重：
    w_curr = min(1, 本赛季场次 / 上赛季场次)
    本赛季样本越少，上赛季权重越高。
    """
    if games_last <= 0 and games_current <= 0:
        return 0.5, 0.5
    if games_last <= 0:
        return 1.0, 0.0
    if games_current <= 0:
        return 0.0, 1.0

    w_curr = min(1.0, games_current / games_last)
    w_last = 1.0 - w_curr
    return round(w_curr, 4), round(w_last, 4)


def blend_rates(
    curr: dict,
    last: dict,
    w_curr: float,
    w_last: float,
) -> dict:
    blended: dict = {}
    for key in RATE_KEYS:
        if key in curr and key in last:
            blended[key] = round(curr[key] * w_curr + last[key] * w_last, 3)
        elif key in curr:
            blended[key] = curr[key]
        elif key in last:
            blended[key] = last[key]
    if "ip" in curr:
        blended["ip"] = curr["ip"]
    blended["weight_current"] = w_curr
    blended["weight_last"] = w_last
    blended["bf_estimated"] = curr.get("bf_estimated", False) or last.get(
        "bf_estimated", False
    )
    return blended


def build_season_comparison(
    current: SeasonStats,
    last: SeasonStats,
    curr_rates: dict,
    last_rates: dict,
) -> SeasonComparison:
    w_curr, w_last = compute_game_weights(current.games, last.games)
    weighted = blend_rates(curr_rates, last_rates, w_curr, w_last)

    deltas: dict[str, float] = {}
    trends: list[str] = []
    for key in RATE_KEYS:
        if key not in curr_rates or key not in last_rates:
            continue
        delta = round(curr_rates[key] - last_rates[key], 3)
        deltas[key] = delta
        trends.append(_trend_sentence(key, delta))

    pct = int(w_curr * 100)
    summary = (
        f"本赛季 {current.games} 场、上赛季 {last.games} 场；"
        f"加权权重 本赛季 {pct}% / 上赛季 {100 - pct}%。"
    )
    if trends:
        summary += " " + "；".join(trends[:4])
        if len(trends) > 4:
            summary += "…"

    return SeasonComparison(
        games_current=current.games,
        games_last=last.games,
        weight_current=w_curr,
        weight_last=w_last,
        current_rates=curr_rates,
        last_rates=last_rates,
        weighted_rates=weighted,
        deltas=deltas,
        summary=summary,
    )


def _trend_sentence(key: str, delta: float) -> str:
    labels = {
        "era": "ERA",
        "fip": "FIP",
        "whip": "WHIP",
        "k9": "K/9",
        "bb9": "BB/9",
        "hr9": "HR/9",
        "k_bb": "K/BB",
        "k_pct": "K%",
    }
    label = labels.get(key, key)
    lower_better = key in LOWER_IS_BETTER

    if abs(delta) < 0.05:
        return f"{label}基本持平"
    improved = (delta < 0) if lower_better else (delta > 0)
    direction = "改善" if improved else "下滑"
    return f"{label}{direction} ({delta:+.2f})"

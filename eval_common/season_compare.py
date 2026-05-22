"""跨赛季加权对比（通用）。"""

from __future__ import annotations

from .models import SeasonComparison


def compute_game_weights(games_current: int, games_last: int) -> tuple[float, float]:
    if games_last <= 0 and games_current <= 0:
        return 0.5, 0.5
    if games_last <= 0:
        return 1.0, 0.0
    if games_current <= 0:
        return 0.0, 1.0
    w_curr = min(1.0, games_current / games_last)
    return round(w_curr, 4), round(1.0 - w_curr, 4)


def blend_rates(
    curr: dict,
    last: dict,
    w_curr: float,
    w_last: float,
    rate_keys: tuple[str, ...],
) -> dict:
    blended: dict = {}
    for key in rate_keys:
        if key in curr and key in last:
            blended[key] = round(curr[key] * w_curr + last[key] * w_last, 4)
        elif key in curr:
            blended[key] = curr[key]
        elif key in last:
            blended[key] = last[key]
    blended["weight_current"] = w_curr
    blended["weight_last"] = w_last
    return blended


def build_season_comparison(
    games_current: int,
    games_last: int,
    curr_rates: dict,
    last_rates: dict,
    rate_keys: tuple[str, ...],
    lower_is_better: set[str],
    label_map: dict[str, str],
) -> SeasonComparison:
    w_curr, w_last = compute_game_weights(games_current, games_last)
    weighted = blend_rates(curr_rates, last_rates, w_curr, w_last, rate_keys)

    deltas: dict[str, float] = {}
    trends: list[str] = []
    for key in rate_keys:
        if key not in curr_rates or key not in last_rates:
            continue
        delta = round(curr_rates[key] - last_rates[key], 4)
        deltas[key] = delta
        label = label_map.get(key, key)
        if abs(delta) < 0.008:
            trends.append(f"{label}基本持平")
        else:
            improved = (delta < 0) if key in lower_is_better else (delta > 0)
            trends.append(f"{label}{'改善' if improved else '下滑'} ({delta:+.3f})")

    pct = int(w_curr * 100)
    summary = (
        f"本赛季 {games_current} 场、上赛季 {games_last} 场；"
        f"加权权重 本赛季 {pct}% / 上赛季 {100 - pct}%。"
    )
    if trends:
        summary += " " + "；".join(trends[:4])
        if len(trends) > 4:
            summary += "…"

    return SeasonComparison(
        games_current=games_current,
        games_last=games_last,
        weight_current=w_curr,
        weight_last=w_last,
        current_rates=curr_rates,
        last_rates=last_rates,
        weighted_rates=weighted,
        deltas=deltas,
        summary=summary,
    )

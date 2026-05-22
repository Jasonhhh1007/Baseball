"""通用评分与等级。"""

from __future__ import annotations

GRADE_THRESHOLDS = [
    (90, "S", "顶尖"),
    (80, "A", "优秀"),
    (65, "B", "良好"),
    (50, "C", "平均"),
    (35, "D", "偏弱"),
    (0, "F", "急需改善"),
]

STATUS_LABELS = {
    "hot": "近五场状态火热（明显优于本赛季）",
    "warm": "近五场状态向好（略优于本赛季）",
    "stable": "近五场状态稳定（与本赛季相当）",
    "cool": "近五场状态偏冷（略差于本赛季）",
    "cold": "近五场状态低迷（明显差于本赛季）",
    "unknown": "未提供近五场数据",
}


def to_grade(score: float) -> tuple[str, str]:
    for threshold, letter, label in GRADE_THRESHOLDS:
        if score >= threshold:
            return letter, label
    return "F", "急需改善"


def rate_score(
    value: float,
    benchmarks: dict,
    *,
    higher_better: bool,
) -> float:
    elite, good, avg, poor = (
        benchmarks["elite"],
        benchmarks["good"],
        benchmarks["avg"],
        benchmarks["poor"],
    )
    if higher_better:
        if value >= elite:
            return 95
        if value >= good:
            return 75 + 20 * (value - good) / (elite - good)
        if value >= avg:
            return 55 + 20 * (value - avg) / (good - avg)
        if value >= poor:
            return 35 + 20 * (value - poor) / (avg - poor)
        return max(10, 35 * (value / poor) if poor else 20)

    if value <= elite:
        return 95
    if value <= good:
        return 75 + 20 * (good - value) / (good - elite)
    if value <= avg:
        return 55 + 20 * (avg - value) / (avg - good)
    if value <= poor:
        return 35 + 20 * (poor - value) / (poor - avg)
    return max(10, 35 - (value - poor) * 8)


def level_label(overall: float, levels: list[tuple[int, str]]) -> str:
    for threshold, label in levels:
        if overall >= threshold:
            return label
    return levels[-1][1]


def count_yoy_improvements(
    deltas: dict,
    keys: tuple[str, ...],
    lower_is_better: set[str],
    *,
    stable_threshold: float = 0.008,
) -> tuple[int, int, int]:
    improved = regressed = stable = 0
    for key in keys:
        if key not in deltas:
            continue
        d = deltas[key]
        if abs(d) < stable_threshold:
            stable += 1
            continue
        lower = key in lower_is_better
        if (d < 0 and lower) or (d > 0 and not lower):
            improved += 1
        else:
            regressed += 1
    return improved, regressed, stable

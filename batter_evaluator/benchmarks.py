"""击球员 MLB 参考基准。"""

RATE_BENCHMARKS = {
    "avg": {"elite": 0.300, "good": 0.280, "avg": 0.250, "poor": 0.220},
    "obp": {"elite": 0.400, "good": 0.360, "avg": 0.320, "poor": 0.290},
    "slg": {"elite": 0.550, "good": 0.480, "avg": 0.410, "poor": 0.370},
    "ops": {"elite": 0.900, "good": 0.820, "avg": 0.730, "poor": 0.650},
    "iso": {"elite": 0.250, "good": 0.200, "avg": 0.160, "poor": 0.120},
    "k_pct": {"elite": 15.0, "good": 18.0, "avg": 22.0, "poor": 28.0},
    "bb_pct": {"elite": 12.0, "good": 10.0, "avg": 8.0, "poor": 5.0},
    "hr_pct": {"elite": 6.5, "good": 5.0, "avg": 3.5, "poor": 2.0},
    "bb_k": {"elite": 0.55, "good": 0.40, "avg": 0.28, "poor": 0.15},
}

RATE_KEYS = ("avg", "obp", "slg", "ops", "iso", "k_pct", "bb_pct", "hr_pct", "bb_k")
LOWER_IS_BETTER = {"k_pct"}
LABELS = {
    "avg": "AVG", "obp": "OBP", "slg": "SLG", "ops": "OPS", "iso": "ISO",
    "k_pct": "K%", "bb_pct": "BB%", "hr_pct": "HR%", "bb_k": "BB/K",
}

LEVEL_BY_OVERALL = [
    (88, "MLB 明星打者 / 前三棒"),
    (78, "MLB 常规先发打者"),
    (68, "MLB 替补 / 指定打击"),
    (58, "大联盟边缘 / 高质量小联盟"),
    (48, "小联盟主力打者"),
    (0, "业余或发展联盟水平"),
]

COMPARE_KEYS = ("ops", "avg", "obp", "slg", "iso", "k_pct", "bb_pct", "hr_pct")
LAST5_COMPARE_KEYS = ("ops", "avg", "obp", "slg", "k_pct")

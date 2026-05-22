"""守备员 MLB 参考基准。"""

RATE_BENCHMARKS = {
    "fpct": {"elite": 0.995, "good": 0.988, "avg": 0.978, "poor": 0.965},
    "err_rate": {"elite": 1.5, "good": 2.8, "avg": 4.5, "poor": 7.0},
    "rf9": {"elite": 5.2, "good": 4.2, "avg": 3.5, "poor": 2.8},
    "dp_rate": {"elite": 12.0, "good": 9.0, "avg": 6.0, "poor": 3.0},
    "chances_per_g": {"elite": 5.5, "good": 4.5, "avg": 3.5, "poor": 2.5},
    "drs": {"elite": 15, "good": 8, "avg": 0, "poor": -8},
    "oaa": {"elite": 12, "good": 6, "avg": 0, "poor": -6},
}

RATE_KEYS = ("fpct", "err_rate", "rf9", "dp_rate", "chances_per_g", "drs", "oaa")
LOWER_IS_BETTER = {"err_rate"}
LABELS = {
    "fpct": "守备率 FPCT",
    "err_rate": "失误率%",
    "rf9": "守备指数 RF9",
    "dp_rate": "双杀率%",
    "chances_per_g": "机会/场",
    "drs": "DRS",
    "oaa": "OAA",
}

LEVEL_BY_OVERALL = [
    (88, "MLB 金手套级守备"),
    (78, "MLB 先发级守备"),
    (68, "MLB 替补 / 指定守位"),
    (58, "大联盟边缘守备"),
    (48, "小联盟主力守备"),
    (0, "业余或发展联盟水平"),
]

COMPARE_KEYS = ("fpct", "err_rate", "rf9", "dp_rate", "drs", "oaa")
LAST5_COMPARE_KEYS = ("fpct", "err_rate", "rf9")

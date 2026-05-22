"""MLB 参考基准（近年联盟大致水平，用于相对比较）。"""

# 九局率基准 (lower is better for ERA/WHIP/FIP/BB9/HR9, higher for K9/K-BB%)
RATE_BENCHMARKS = {
    "k9": {"elite": 10.5, "good": 9.0, "avg": 8.2, "poor": 6.5},
    "bb9": {"elite": 2.0, "good": 2.8, "avg": 3.3, "poor": 4.2},  # 越低越好
    "k_bb": {"elite": 4.5, "good": 3.0, "avg": 2.2, "poor": 1.2},
    "hr9": {"elite": 0.8, "good": 1.1, "avg": 1.3, "poor": 1.8},
    "era": {"elite": 2.80, "good": 3.50, "avg": 4.20, "poor": 5.00},
    "whip": {"elite": 1.00, "good": 1.15, "avg": 1.28, "poor": 1.45},
    "fip": {"elite": 2.90, "good": 3.60, "avg": 4.25, "poor": 5.10},
    "k_pct": {"elite": 28.0, "good": 24.0, "avg": 22.0, "poor": 17.0},
    "bb_pct": {"elite": 5.5, "good": 7.5, "avg": 8.5, "poor": 11.0},  # 越低越好
}

GRADE_THRESHOLDS = [
    (90, "S", "顶尖"),
    (80, "A", "优秀"),
    (65, "B", "良好"),
    (50, "C", "平均"),
    (35, "D", "偏弱"),
    (0, "F", "急需改善"),
]

LEVEL_BY_OVERALL = [
    (88, "MLB 先发王牌级"),
    (78, "MLB 稳定先发 / 顶级中继"),
    (68, "MLB 轮换末 / 优质牛棚"),
    (58, "大联盟边缘 / 高质量小联盟"),
    (48, "小联盟主力"),
    (0, "业余或发展联盟水平"),
]

STATUS_LABELS = {
    "hot": "近五场状态火热（明显优于本赛季）",
    "warm": "近五场状态向好（略优于本赛季）",
    "stable": "近五场状态稳定（与本赛季相当）",
    "cool": "近五场状态偏冷（略差于本赛季）",
    "cold": "近五场状态低迷（明显差于本赛季）",
    "unknown": "未提供近五场数据",
}

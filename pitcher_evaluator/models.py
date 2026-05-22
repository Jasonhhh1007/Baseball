"""投手数据模型。"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class StatsBlock:
    """单段统计（赛季或近五场）。"""

    ip: float = 0.0
    k: int = 0
    bb: int = 0
    h: int = 0
    hr: int = 0
    er: Optional[int] = None
    bf: Optional[int] = None
    era: Optional[float] = None
    whip: Optional[float] = None
    fip: Optional[float] = None


@dataclass
class SeasonStats(StatsBlock):
    """单赛季累计数据。"""

    games: int = 0  # 出场场次 G


@dataclass
class PitcherInput:
    """投手完整输入。"""

    name: str = "未知投手"
    current: Optional[SeasonStats] = None  # 本赛季
    last: Optional[SeasonStats] = None  # 上赛季
    last5: Optional[StatsBlock] = None  # 近五场合计


@dataclass
class DimensionScore:
    """单项维度评分。"""

    name: str
    score: float
    grade: str
    summary: str
    metrics: dict = field(default_factory=dict)


@dataclass
class SeasonComparison:
    """跨赛季加权对比结果。"""

    games_current: int
    games_last: int
    weight_current: float
    weight_last: float
    current_rates: dict
    last_rates: dict
    weighted_rates: dict
    deltas: dict
    summary: str


@dataclass
class EvaluationReport:
    """完整测评报告。"""

    pitcher_name: str
    overall_score: float
    overall_grade: str
    level_label: str
    status_label: str
    dimensions: list[DimensionScore]
    derived_stats: dict
    insights: list[str]
    warnings: list[str]
    season_comparison: Optional[SeasonComparison] = None
    last5_stats: Optional[dict] = None
    commentary: Optional["PitcherCommentary"] = None  # noqa: F821

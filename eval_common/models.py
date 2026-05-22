"""通用数据模型（投手/击球员/守备员共用结构）。"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class StatsBlock:
    """单段统计基类（子类在各模块扩展字段）。"""

    pass


@dataclass
class SeasonStats:
    games: int = 0


@dataclass
class PlayerInput:
    name: str = "未知球员"
    current: Optional[SeasonStats] = None
    last: Optional[SeasonStats] = None
    last5: Optional[StatsBlock] = None


@dataclass
class DimensionScore:
    name: str
    score: float
    grade: str
    summary: str
    metrics: dict = field(default_factory=dict)


@dataclass
class SeasonComparison:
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
class CommentarySection:
    title: str
    verdict: str
    summary: str
    paragraphs: list[str] = field(default_factory=list)
    highlights: list[str] = field(default_factory=list)


@dataclass
class PitcherCommentary:
    overview: str
    current_season: CommentarySection | None = None
    season_comparison: CommentarySection | None = None
    last5_trend: CommentarySection | None = None
    conclusion: str = ""


@dataclass
class EvaluationReport:
    player_name: str
    role: str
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
    commentary: Optional[PitcherCommentary] = None

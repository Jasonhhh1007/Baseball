"""击球员数据模型。"""

from dataclasses import dataclass
from typing import Optional

from eval_common.models import (
    CommentarySection,
    DimensionScore,
    EvaluationReport,
    PitcherCommentary,
    SeasonComparison,
)


@dataclass
class BatterStatsBlock:
    pa: int = 0
    ab: int = 0
    h: int = 0
    doubles: int = 0
    triples: int = 0
    hr: int = 0
    bb: int = 0
    so: int = 0
    hbp: int = 0
    sf: int = 0
    rbi: int = 0
    r: int = 0
    sb: int = 0
    avg: Optional[float] = None
    obp: Optional[float] = None
    slg: Optional[float] = None
    ops: Optional[float] = None


@dataclass
class BatterSeasonStats(BatterStatsBlock):
    games: int = 0


@dataclass
class BatterInput:
    name: str = "未知击球员"
    current: Optional[BatterSeasonStats] = None
    last: Optional[BatterSeasonStats] = None
    last5: Optional[BatterStatsBlock] = None


__all__ = [
    "BatterStatsBlock",
    "BatterSeasonStats",
    "BatterInput",
    "CommentarySection",
    "DimensionScore",
    "EvaluationReport",
    "PitcherCommentary",
    "SeasonComparison",
]

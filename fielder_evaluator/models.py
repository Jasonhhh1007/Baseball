"""守备员数据模型。"""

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
class FielderStatsBlock:
    inn: float = 0.0
    po: int = 0
    a: int = 0
    e: int = 0
    dp: int = 0
    position: str = ""
    drs: Optional[float] = None
    oaa: Optional[float] = None
    fpct: Optional[float] = None


@dataclass
class FielderSeasonStats(FielderStatsBlock):
    games: int = 0


@dataclass
class FielderInput:
    name: str = "未知守备员"
    current: Optional[FielderSeasonStats] = None
    last: Optional[FielderSeasonStats] = None
    last5: Optional[FielderStatsBlock] = None

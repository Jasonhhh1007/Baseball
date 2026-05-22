"""击球员测评分析引擎。"""

from __future__ import annotations

from eval_common.grading import STATUS_LABELS, count_yoy_improvements, level_label, rate_score, to_grade
from eval_common.models import DimensionScore, EvaluationReport, PitcherCommentary, SeasonComparison
from eval_common.season_compare import blend_rates, build_season_comparison, compute_game_weights

from .benchmarks import (
    COMPARE_KEYS,
    LABELS,
    LAST5_COMPARE_KEYS,
    LEVEL_BY_OVERALL,
    LOWER_IS_BETTER,
    RATE_BENCHMARKS,
    RATE_KEYS,
)
from .commentary import BatterCommentaryBuilder
from .metrics import compute_batter_rates
from .models import BatterInput, BatterSeasonStats, BatterStatsBlock


class BatterAnalyzer:
    def analyze(self, player: BatterInput) -> EvaluationReport:
        if not player.current and not player.last:
            raise ValueError("请至少填写本赛季或上赛季数据")

        curr_rates = (
            compute_batter_rates(player.current)
            if player.current and (player.current.pa > 0 or player.current.ab > 0)
            else None
        )
        last_rates = (
            compute_batter_rates(player.last)
            if player.last and (player.last.pa > 0 or player.last.ab > 0)
            else None
        )

        eval_rates, season_comp = self._resolve_eval_rates(player, curr_rates, last_rates)

        dimensions = [
            self._score_production(eval_rates),
            self._score_on_base(eval_rates),
            self._score_power(eval_rates),
            self._score_discipline(eval_rates),
        ]
        weights = [0.32, 0.26, 0.28, 0.14]
        overall = sum(d.score * w for d, w in zip(dimensions, weights))
        grade, _ = to_grade(overall)

        last5_rates = None
        if player.last5 and (player.last5.pa > 0 or player.last5.ab > 0):
            last5_rates = compute_batter_rates(player.last5)

        status_key = self._assess_last5(last5_rates, curr_rates or eval_rates)

        commentary = BatterCommentaryBuilder().build(
            name=player.name,
            overall_score=round(overall, 1),
            overall_grade=grade,
            level_label=level_label(overall, LEVEL_BY_OVERALL),
            status_key=status_key,
            curr_rates=curr_rates,
            last_rates=last_rates,
            last5_rates=last5_rates,
            season_comp=season_comp,
            dimensions=dimensions,
            current=player.current,
        )

        return EvaluationReport(
            player_name=player.name,
            role="batter",
            overall_score=round(overall, 1),
            overall_grade=grade,
            level_label=level_label(overall, LEVEL_BY_OVERALL),
            status_label=STATUS_LABELS[status_key],
            dimensions=dimensions,
            derived_stats=eval_rates,
            insights=_insights_from_commentary(commentary),
            warnings=self._warnings(player, eval_rates, season_comp),
            season_comparison=season_comp,
            last5_stats=last5_rates,
            commentary=commentary,
        )

    def _resolve_eval_rates(self, player, curr_rates, last_rates):
        season_comp = None
        if curr_rates and last_rates and player.current and player.last:
            w_curr, w_last = compute_game_weights(
                player.current.games, player.last.games
            )
            eval_rates = blend_rates(curr_rates, last_rates, w_curr, w_last, RATE_KEYS)
            season_comp = build_season_comparison(
                player.current.games,
                player.last.games,
                curr_rates,
                last_rates,
                RATE_KEYS,
                LOWER_IS_BETTER,
                LABELS,
            )
            eval_rates["evaluation_basis"] = (
                f"加权综合（本赛季 {int(w_curr * 100)}% + 上赛季 {int(w_last * 100)}%）"
            )
        elif curr_rates:
            eval_rates = {**curr_rates, "evaluation_basis": "本赛季数据"}
        else:
            eval_rates = {**last_rates, "evaluation_basis": "上赛季数据"}  # type: ignore
        return eval_rates, season_comp

    def _assess_last5(self, last5: dict | None, season: dict | None) -> str:
        if not last5 or not season:
            return "unknown"
        improved, regressed, _ = count_yoy_improvements(
            {k: last5[k] - season[k] for k in LAST5_COMPARE_KEYS if k in last5 and k in season},
            LAST5_COMPARE_KEYS,
            LOWER_IS_BETTER,
            stable_threshold=0.02,
        )
        if improved >= 2 and regressed == 0:
            return "hot"
        if regressed >= 2 and improved == 0:
            return "cold"
        if improved >= 1 and regressed == 0:
            return "warm"
        if regressed >= 1 and improved == 0:
            return "cool"
        return "stable"

    def _score_production(self, d: dict) -> DimensionScore:
        s = (
            rate_score(d["ops"], RATE_BENCHMARKS["ops"], higher_better=True) * 0.55
            + rate_score(d["iso"], RATE_BENCHMARKS["iso"], higher_better=True) * 0.45
        )
        grade, label = to_grade(s)
        return DimensionScore(
            name="进攻产出 (Production)",
            score=round(s, 1),
            grade=grade,
            summary=f"{label} — OPS={d['ops']}, ISO={d['iso']}",
            metrics={"ops": d["ops"], "iso": d["iso"]},
        )

    def _score_on_base(self, d: dict) -> DimensionScore:
        s = (
            rate_score(d["obp"], RATE_BENCHMARKS["obp"], higher_better=True) * 0.6
            + rate_score(d["bb_pct"], RATE_BENCHMARKS["bb_pct"], higher_better=True) * 0.4
        )
        grade, label = to_grade(s)
        return DimensionScore(
            name="上垒能力 (On-Base)",
            score=round(s, 1),
            grade=grade,
            summary=f"{label} — OBP={d['obp']}, BB%={d['bb_pct']}%",
            metrics={"obp": d["obp"], "bb_pct": d["bb_pct"]},
        )

    def _score_power(self, d: dict) -> DimensionScore:
        s = (
            rate_score(d["slg"], RATE_BENCHMARKS["slg"], higher_better=True) * 0.5
            + rate_score(d["hr_pct"], RATE_BENCHMARKS["hr_pct"], higher_better=True) * 0.5
        )
        grade, label = to_grade(s)
        return DimensionScore(
            name="长打力量 (Power)",
            score=round(s, 1),
            grade=grade,
            summary=f"{label} — SLG={d['slg']}, HR%={d['hr_pct']}%",
            metrics={"slg": d["slg"], "hr_pct": d["hr_pct"]},
        )

    def _score_discipline(self, d: dict) -> DimensionScore:
        s = (
            rate_score(d["k_pct"], RATE_BENCHMARKS["k_pct"], higher_better=False) * 0.5
            + rate_score(d["bb_k"], RATE_BENCHMARKS["bb_k"], higher_better=True) * 0.5
        )
        grade, label = to_grade(s)
        return DimensionScore(
            name="打击纪律 (Discipline)",
            score=round(s, 1),
            grade=grade,
            summary=f"{label} — K%={d['k_pct']}%, BB/K={d['bb_k']}",
            metrics={"k_pct": d["k_pct"], "bb_k": d["bb_k"]},
        )

    def _warnings(self, player, eval_rates, season_comp) -> list[str]:
        w: list[str] = []
        if player.current and player.current.pa < 80:
            w.append("本赛季打席样本较少 (<80 PA)，评分波动大。")
        if season_comp and season_comp.weight_current < 0.35:
            w.append(
                f"本赛季仅 {season_comp.games_current} 场，对比以上赛季为主 "
                f"({int(season_comp.weight_last * 100)}%)。"
            )
        if not player.last5 or (player.last5.pa <= 0 and player.last5.ab <= 0):
            w.append("未填写近五场数据，无法评估近期打击状态。")
        if eval_rates["k_pct"] > RATE_BENCHMARKS["k_pct"]["poor"]:
            w.append("三振率偏高，需改善选球与两击应对。")
        return w


def _insights_from_commentary(c: PitcherCommentary | None) -> list[str]:
    if not c:
        return []
    out = [c.overview]
    for sec in (c.current_season, c.season_comparison, c.last5_trend):
        if sec:
            out.append(f"【{sec.title}】{sec.verdict}：{sec.summary}")
    if c.conclusion:
        out.append(c.conclusion)
    return out

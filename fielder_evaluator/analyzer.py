"""守备员测评分析引擎。"""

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
from .commentary import FielderCommentaryBuilder
from .metrics import compute_fielder_rates
from .models import FielderInput, FielderSeasonStats, FielderStatsBlock


class FielderAnalyzer:
    def analyze(self, player: FielderInput) -> EvaluationReport:
        if not player.current and not player.last:
            raise ValueError("请至少填写本赛季或上赛季数据")

        curr_rates = (
            compute_fielder_rates(player.current, player.current.games)
            if player.current
            else None
        )
        last_rates = (
            compute_fielder_rates(player.last, player.last.games)
            if player.last
            else None
        )

        eval_rates, season_comp = self._resolve_eval(player, curr_rates, last_rates)

        dimensions = [
            self._score_hands(eval_rates),
            self._score_range(eval_rates),
            self._score_turn(eval_rates),
            self._score_advanced(eval_rates),
        ]
        weights = [0.35, 0.28, 0.17, 0.20]
        overall = sum(d.score * w for d, w in zip(dimensions, weights))
        grade, _ = to_grade(overall)

        last5_rates = None
        if player.last5:
            g5 = 5
            last5_rates = compute_fielder_rates(player.last5, g5)

        status_key = self._assess_last5(last5_rates, curr_rates or eval_rates)

        commentary = FielderCommentaryBuilder().build(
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
            role="fielder",
            overall_score=round(overall, 1),
            overall_grade=grade,
            level_label=level_label(overall, LEVEL_BY_OVERALL),
            status_label=STATUS_LABELS[status_key],
            dimensions=dimensions,
            derived_stats=eval_rates,
            insights=_insights(commentary),
            warnings=self._warnings(player, eval_rates, season_comp),
            season_comparison=season_comp,
            last5_stats=last5_rates,
            commentary=commentary,
        )

    def _resolve_eval(self, player, curr_rates, last_rates):
        keys = tuple(k for k in RATE_KEYS if not (
            curr_rates and k not in curr_rates and last_rates and k not in last_rates
        ))
        season_comp = None
        if curr_rates and last_rates and player.current and player.last:
            w_curr, w_last = compute_game_weights(
                player.current.games, player.last.games
            )
            blend_keys = tuple(
                k for k in RATE_KEYS
                if k in curr_rates and k in last_rates
            )
            eval_rates = blend_rates(curr_rates, last_rates, w_curr, w_last, blend_keys)
            season_comp = build_season_comparison(
                player.current.games,
                player.last.games,
                curr_rates,
                last_rates,
                blend_keys,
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

    def _assess_last5(self, last5, season):
        if not last5 or not season:
            return "unknown"
        deltas = {
            k: last5[k] - season[k]
            for k in LAST5_COMPARE_KEYS
            if k in last5 and k in season
        }
        imp, reg, _ = count_yoy_improvements(deltas, LAST5_COMPARE_KEYS, LOWER_IS_BETTER, stable_threshold=0.3)
        if imp >= 2 and reg == 0:
            return "hot"
        if reg >= 2 and imp == 0:
            return "cold"
        if imp >= 1 and reg == 0:
            return "warm"
        if reg >= 1 and imp == 0:
            return "cool"
        return "stable"

    def _score_hands(self, d: dict) -> DimensionScore:
        s = (
            rate_score(d["fpct"], RATE_BENCHMARKS["fpct"], higher_better=True) * 0.55
            + rate_score(d["err_rate"], RATE_BENCHMARKS["err_rate"], higher_better=False) * 0.45
        )
        grade, label = to_grade(s)
        return DimensionScore(
            name="手套可靠 (Sure Hands)",
            score=round(s, 1),
            grade=grade,
            summary=f"{label} — FPCT={d['fpct']}, 失误率={d['err_rate']}%",
            metrics={"fpct": d["fpct"], "err_rate": d["err_rate"]},
        )

    def _score_range(self, d: dict) -> DimensionScore:
        s = (
            rate_score(d["rf9"], RATE_BENCHMARKS["rf9"], higher_better=True) * 0.6
            + rate_score(d["chances_per_g"], RATE_BENCHMARKS["chances_per_g"], higher_better=True) * 0.4
        )
        grade, label = to_grade(s)
        return DimensionScore(
            name="守备范围 (Range)",
            score=round(s, 1),
            grade=grade,
            summary=f"{label} — RF9={d['rf9']}, 机会/场={d['chances_per_g']}",
            metrics={"rf9": d["rf9"], "chances_per_g": d["chances_per_g"]},
        )

    def _score_turn(self, d: dict) -> DimensionScore:
        s = rate_score(d["dp_rate"], RATE_BENCHMARKS["dp_rate"], higher_better=True)
        grade, label = to_grade(s)
        return DimensionScore(
            name="双杀/转换 (Turn DP)",
            score=round(s, 1),
            grade=grade,
            summary=f"{label} — 双杀率={d['dp_rate']}%",
            metrics={"dp_rate": d["dp_rate"]},
        )

    def _score_advanced(self, d: dict) -> DimensionScore:
        if "drs" in d and "oaa" in d:
            s = (
                rate_score(d["drs"], RATE_BENCHMARKS["drs"], higher_better=True) * 0.5
                + rate_score(d["oaa"], RATE_BENCHMARKS["oaa"], higher_better=True) * 0.5
            )
            summary = f"DRS={d['drs']}, OAA={d['oaa']}"
        elif "drs" in d:
            s = rate_score(d["drs"], RATE_BENCHMARKS["drs"], higher_better=True)
            summary = f"DRS={d['drs']}"
        elif "oaa" in d:
            s = rate_score(d["oaa"], RATE_BENCHMARKS["oaa"], higher_better=True)
            summary = f"OAA={d['oaa']}"
        else:
            s = (
                rate_score(d["fpct"], RATE_BENCHMARKS["fpct"], higher_better=True) * 0.5
                + rate_score(d["rf9"], RATE_BENCHMARKS["rf9"], higher_better=True) * 0.5
            )
            summary = "未提供 DRS/OAA，以基础守备率与范围代替"
        grade, label = to_grade(s)
        return DimensionScore(
            name="高级守备 (Advanced)",
            score=round(s, 1),
            grade=grade,
            summary=f"{label} — {summary}",
            metrics={k: d[k] for k in ("drs", "oaa") if k in d},
        )

    def _warnings(self, player, eval_rates, season_comp) -> list[str]:
        w: list[str] = []
        if player.current and player.current.inn < 40:
            w.append("本赛季守备局数较少 (<40 INN)，评分仅供参考。")
        if season_comp and season_comp.weight_current < 0.35:
            w.append(f"本赛季仅 {season_comp.games_current} 场，对比以上赛季为主。")
        if not player.last5:
            w.append("未填写近五场守备数据，无法评估近期状态。")
        if "drs" not in eval_rates and "oaa" not in eval_rates:
            w.append("未提供 DRS/OAA，高级守备维度由基础数据推算。")
        if eval_rates["err_rate"] > RATE_BENCHMARKS["err_rate"]["poor"]:
            w.append("失误率偏高，需强化传接球稳定性。")
        return w


def _insights(c):
    if not c:
        return []
    out = [c.overview]
    for sec in (c.current_season, c.season_comparison, c.last5_trend):
        if sec:
            out.append(f"【{sec.title}】{sec.verdict}：{sec.summary}")
    if c.conclusion:
        out.append(c.conclusion)
    return out

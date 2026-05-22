"""投手测评分析引擎。"""

from __future__ import annotations

from .benchmarks import (
    GRADE_THRESHOLDS,
    LEVEL_BY_OVERALL,
    RATE_BENCHMARKS,
    STATUS_LABELS,
)
from .models import (
    DimensionScore,
    EvaluationReport,
    PitcherInput,
    SeasonComparison,
    SeasonStats,
    StatsBlock,
)
from .commentary import CommentaryBuilder
from .season_compare import blend_rates, build_season_comparison, compute_game_weights


class PitcherAnalyzer:
    """根据基础与高阶数据评估投手水平、跨赛季对比与近五场状态。"""

    FIP_CONSTANT = 3.10

    def analyze(self, pitcher: PitcherInput) -> EvaluationReport:
        if not pitcher.current and not pitcher.last:
            raise ValueError("请至少填写本赛季或上赛季数据")

        curr_rates = (
            self._compute_derived(pitcher.current)
            if pitcher.current and pitcher.current.ip > 0
            else None
        )
        last_rates = (
            self._compute_derived(pitcher.last)
            if pitcher.last and pitcher.last.ip > 0
            else None
        )

        eval_rates, season_comp = self._resolve_evaluation_rates(
            pitcher, curr_rates, last_rates
        )

        dimensions = [
            self._score_stuff(eval_rates),
            self._score_control(eval_rates),
            self._score_run_prevention(eval_rates),
            self._score_contact(eval_rates),
        ]
        weights = [0.28, 0.24, 0.32, 0.16]
        overall = sum(d.score * w for d, w in zip(dimensions, weights))
        grade, _ = self._to_grade(overall)
        level = self._level_label(overall)

        last5_rates = None
        if pitcher.last5 and pitcher.last5.ip > 0:
            last5_rates = self._compute_derived(pitcher.last5)

        status_key = self._assess_last5_status(
            last5_rates, curr_rates or eval_rates
        )

        commentary = CommentaryBuilder().build(
            name=pitcher.name,
            overall_score=round(overall, 1),
            overall_grade=grade,
            level_label=level,
            status_key=status_key,
            curr_rates=curr_rates,
            last_rates=last_rates,
            last5_rates=last5_rates,
            season_comp=season_comp,
            dimensions=dimensions,
            current=pitcher.current,
        )

        insights = self._build_insights(commentary)
        warnings = self._build_warnings(pitcher, eval_rates, season_comp)

        return EvaluationReport(
            pitcher_name=pitcher.name,
            overall_score=round(overall, 1),
            overall_grade=grade,
            level_label=level,
            status_label=STATUS_LABELS[status_key],
            dimensions=dimensions,
            derived_stats=eval_rates,
            insights=insights,
            warnings=warnings,
            season_comparison=season_comp,
            last5_stats=last5_rates,
            commentary=commentary,
        )

    def _resolve_evaluation_rates(
        self,
        pitcher: PitcherInput,
        curr_rates: dict | None,
        last_rates: dict | None,
    ) -> tuple[dict, SeasonComparison | None]:
        season_comp = None

        if curr_rates and last_rates and pitcher.current and pitcher.last:
            w_curr, w_last = compute_game_weights(
                pitcher.current.games, pitcher.last.games
            )
            eval_rates = blend_rates(curr_rates, last_rates, w_curr, w_last)
            season_comp = build_season_comparison(
                pitcher.current, pitcher.last, curr_rates, last_rates
            )
            eval_rates["evaluation_basis"] = (
                f"加权综合（本赛季 {int(w_curr * 100)}% + 上赛季 {int(w_last * 100)}%）"
            )
        elif curr_rates:
            eval_rates = {**curr_rates, "evaluation_basis": "本赛季数据"}
        else:
            eval_rates = {**last_rates, "evaluation_basis": "上赛季数据"}  # type: ignore

        return eval_rates, season_comp

    def _compute_derived(self, block: StatsBlock) -> dict:
        ip = block.ip
        if ip <= 0:
            raise ValueError("局数 (IP) 必须大于 0")

        k9 = (block.k / ip) * 9
        bb9 = (block.bb / ip) * 9
        hr9 = (block.hr / ip) * 9
        k_bb = block.k / block.bb if block.bb > 0 else float(block.k)

        er = block.er if block.er is not None else self._estimate_er(block)
        era = block.era if block.era is not None else (er / ip) * 9
        whip = block.whip if block.whip is not None else (block.bb + block.h) / ip

        fip = block.fip
        if fip is None:
            fip = ((13 * block.hr) + (3 * block.bb) - (2 * block.k)) / ip + self.FIP_CONSTANT

        bf = block.bf if block.bf is not None else int(
            block.k + block.bb + block.h + (ip * 2.5)
        )
        k_pct = (block.k / bf * 100) if bf > 0 else 0.0
        bb_pct = (block.bb / bf * 100) if bf > 0 else 0.0
        k_bb_pct = k_pct - bb_pct
        era_fip_gap = era - fip

        return {
            "ip": ip,
            "k9": round(k9, 2),
            "bb9": round(bb9, 2),
            "hr9": round(hr9, 2),
            "k_bb": round(k_bb, 2),
            "era": round(era, 2),
            "whip": round(whip, 3),
            "fip": round(fip, 2),
            "k_pct": round(k_pct, 1),
            "bb_pct": round(bb_pct, 1),
            "k_bb_pct": round(k_bb_pct, 1),
            "era_fip_gap": round(era_fip_gap, 2),
            "bf_estimated": block.bf is None,
        }

    @staticmethod
    def _estimate_er(block: StatsBlock) -> int:
        if block.era is not None:
            return int(round(block.era * block.ip / 9))
        return int(round((block.h * 0.45) + (block.hr * 1.2) + (block.bb * 0.25)))

    def _assess_last5_status(
        self, last5: dict | None, season: dict | None
    ) -> str:
        """近五场 vs 本赛季（无近五场数据则 unknown）。"""
        if not last5 or not season:
            return "unknown"

        era_delta = last5["era"] - season["era"]
        k9_delta = last5["k9"] - season["k9"]
        bb9_delta = last5["bb9"] - season["bb9"]

        hot_signals = sum([
            era_delta < -0.8,
            k9_delta > 1.2,
            bb9_delta < -0.6,
        ])
        cold_signals = sum([
            era_delta > 1.0,
            k9_delta < -1.2,
            bb9_delta > 0.8,
        ])

        if hot_signals >= 2 and cold_signals == 0:
            return "hot"
        if cold_signals >= 2 and hot_signals == 0:
            return "cold"
        if hot_signals >= 1 and cold_signals == 0:
            return "warm"
        if cold_signals >= 1 and hot_signals == 0:
            return "cool"
        return "stable"

    def _score_stuff(self, d: dict) -> DimensionScore:
        s1 = self._rate_score(d["k9"], "k9", higher_better=True)
        s2 = self._rate_score(d["k_pct"], "k_pct", higher_better=True)
        score = s1 * 0.55 + s2 * 0.45
        grade, label = self._to_grade(score)
        return DimensionScore(
            name="三振能力 (Stuff)",
            score=round(score, 1),
            grade=grade,
            summary=f"{label} — K/9={d['k9']}, K%={d['k_pct']}%",
            metrics={"k9": d["k9"], "k_pct": d["k_pct"]},
        )

    def _score_control(self, d: dict) -> DimensionScore:
        s1 = self._rate_score(d["bb9"], "bb9", higher_better=False)
        s2 = self._rate_score(d["bb_pct"], "bb_pct", higher_better=False)
        s3 = self._rate_score(d["k_bb"], "k_bb", higher_better=True)
        score = s1 * 0.35 + s2 * 0.30 + s3 * 0.35
        grade, label = self._to_grade(score)
        return DimensionScore(
            name="控球 (Control)",
            score=round(score, 1),
            grade=grade,
            summary=f"{label} — BB/9={d['bb9']}, K/BB={d['k_bb']}",
            metrics={"bb9": d["bb9"], "bb_pct": d["bb_pct"], "k_bb": d["k_bb"]},
        )

    def _score_run_prevention(self, d: dict) -> DimensionScore:
        s1 = self._rate_score(d["era"], "era", higher_better=False)
        s2 = self._rate_score(d["whip"], "whip", higher_better=False)
        s3 = self._rate_score(d["fip"], "fip", higher_better=False)
        score = s1 * 0.35 + s2 * 0.30 + s3 * 0.35
        grade, label = self._to_grade(score)
        return DimensionScore(
            name="防失分 (Run Prevention)",
            score=round(score, 1),
            grade=grade,
            summary=f"{label} — ERA={d['era']}, WHIP={d['whip']}, FIP={d['fip']}",
            metrics={"era": d["era"], "whip": d["whip"], "fip": d["fip"]},
        )

    def _score_contact(self, d: dict) -> DimensionScore:
        s_hr = self._rate_score(d["hr9"], "hr9", higher_better=False)
        gap = d["era_fip_gap"]
        if gap <= 0.3:
            luck_score = 85
        elif gap <= 0.8:
            luck_score = 65
        elif gap <= 1.5:
            luck_score = 45
        else:
            luck_score = 25
        score = s_hr * 0.6 + luck_score * 0.4
        grade, label = self._to_grade(score)
        gap_note = "ERA≈FIP" if abs(gap) < 0.4 else (
            f"ERA 高于 FIP {gap}" if gap > 0 else f"ERA 低于 FIP {abs(gap)}"
        )
        return DimensionScore(
            name="被打击质量 / 运气因子",
            score=round(score, 1),
            grade=grade,
            summary=f"{label} — HR/9={d['hr9']}, {gap_note}",
            metrics={"hr9": d["hr9"], "era_fip_gap": d["era_fip_gap"]},
        )

    def _rate_score(self, value: float, key: str, *, higher_better: bool) -> float:
        b = RATE_BENCHMARKS[key]
        elite, good, avg, poor = b["elite"], b["good"], b["avg"], b["poor"]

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

    @staticmethod
    def _to_grade(score: float) -> tuple[str, str]:
        for threshold, letter, label in GRADE_THRESHOLDS:
            if score >= threshold:
                return letter, label
        return "F", "急需改善"

    @staticmethod
    def _level_label(overall: float) -> str:
        for threshold, label in LEVEL_BY_OVERALL:
            if overall >= threshold:
                return label
        return LEVEL_BY_OVERALL[-1][1]

    def _build_insights(self, commentary) -> list[str]:
        """从结构化点评提取要点列表（供快速浏览）。"""
        if not commentary:
            return []
        insights: list[str] = [commentary.overview]
        for sec in (
            commentary.current_season,
            commentary.season_comparison,
            commentary.last5_trend,
        ):
            if sec:
                insights.append(f"【{sec.title}】{sec.verdict}：{sec.summary}")
        if commentary.conclusion:
            insights.append(commentary.conclusion)
        return insights

    def _build_warnings(
        self,
        pitcher: PitcherInput,
        eval_rates: dict,
        season_comp: SeasonComparison | None,
    ) -> list[str]:
        warnings: list[str] = []
        if eval_rates.get("bf_estimated"):
            warnings.append("部分数据未提供 BF，K%/BB% 为估算值。")

        if pitcher.current and pitcher.current.ip < 20:
            warnings.append("本赛季样本局数较少 (<20 IP)，评分波动大。")

        if season_comp and season_comp.weight_current < 0.35:
            warnings.append(
                f"本赛季仅 {season_comp.games_current} 场，加权对比以上赛季为主 "
                f"({int(season_comp.weight_last * 100)}%)，结论仅供参考。"
            )

        if not pitcher.last5 or pitcher.last5.ip <= 0:
            warnings.append("未填写近五场数据，无法评估近期状态。")

        if pitcher.last5 and pitcher.last5.ip < 10:
            warnings.append("近五场累计局数偏少，近期状态判断可能不准。")

        if eval_rates["bb9"] > RATE_BENCHMARKS["bb9"]["poor"]:
            warnings.append("保送率过高，是失分与局数消耗的主要风险。")
        return warnings

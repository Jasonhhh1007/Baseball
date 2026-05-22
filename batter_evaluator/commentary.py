"""击球员文字点评。"""

from __future__ import annotations

from eval_common.grading import STATUS_LABELS, count_yoy_improvements
from eval_common.models import CommentarySection, DimensionScore, PitcherCommentary, SeasonComparison

from .benchmarks import COMPARE_KEYS, LABELS, LOWER_IS_BETTER, RATE_BENCHMARKS
from .models import BatterSeasonStats


class BatterCommentaryBuilder:
    def build(
        self,
        *,
        name: str,
        overall_score: float,
        overall_grade: str,
        level_label: str,
        status_key: str,
        curr_rates: dict | None,
        last_rates: dict | None,
        last5_rates: dict | None,
        season_comp: SeasonComparison | None,
        dimensions: list[DimensionScore],
        current: BatterSeasonStats | None,
    ) -> PitcherCommentary:
        curr_sec = self._current(curr_rates, dimensions, current) if curr_rates else None
        yoy_sec = self._yoy(season_comp) if season_comp else None
        l5_sec = self._last5(last5_rates, curr_rates, status_key) if last5_rates and curr_rates else None

        overview = f"{name} 综合评分 {overall_score} 分（{overall_grade}），定位「{level_label}」。"
        if curr_sec:
            overview += curr_sec.verdict + "。"
        if yoy_sec:
            overview += yoy_sec.verdict + "。"
        if l5_sec:
            overview += l5_sec.verdict + "。"

        return PitcherCommentary(
            overview=overview,
            current_season=curr_sec,
            season_comparison=yoy_sec,
            last5_trend=l5_sec,
            conclusion=self._conclusion(curr_sec, yoy_sec, l5_sec, status_key),
        )

    def _current(self, d: dict, dimensions, season) -> CommentarySection:
        games = season.games if season else 0
        avg_dim = sum(x.score for x in dimensions) / len(dimensions)
        if avg_dim >= 80:
            verdict = "本赛季进攻表现优秀"
        elif avg_dim >= 65:
            verdict = "本赛季进攻表现良好"
        elif avg_dim >= 50:
            verdict = "本赛季进攻表现中等"
        else:
            verdict = "本赛季进攻产出偏弱"

        paragraphs = [
            f"本赛季 {games} 场、{d['pa']} 打席：AVG {d['avg']} / OBP {d['obp']} / "
            f"SLG {d['slg']} / OPS {d['ops']}。K% {d['k_pct']}，BB% {d['bb_pct']}，HR% {d['hr_pct']}。",
        ]
        if d["ops"] >= RATE_BENCHMARKS["ops"]["elite"]:
            paragraphs.append("OPS 达到精英水准，具备显著进攻威胁。")
        if d["k_pct"] > RATE_BENCHMARKS["k_pct"]["poor"]:
            paragraphs.append("三振率偏高，攻撃稳定性受选球与接触质量影响。")
        if d["bb_pct"] >= RATE_BENCHMARKS["bb_pct"]["good"] and d["iso"] < RATE_BENCHMARKS["iso"]["avg"]:
            paragraphs.append("「高保送、低长打」型：上垒贡献大但缺乏爆发力。")

        highlights = []
        if d["ops"] >= RATE_BENCHMARKS["ops"]["good"]:
            highlights.append(f"优势：OPS {d['ops']} 优秀")
        if d["obp"] >= RATE_BENCHMARKS["obp"]["good"]:
            highlights.append(f"优势：上垒率 OBP {d['obp']}")
        if d["k_pct"] > RATE_BENCHMARKS["k_pct"]["avg"]:
            highlights.append(f"待改善：K% {d['k_pct']}% 偏高")

        return CommentarySection(
            title="本赛季进攻表现",
            verdict=verdict,
            summary=f"OPS {d['ops']} · AVG {d['avg']} · 维度均分 {avg_dim:.0f}",
            paragraphs=paragraphs,
            highlights=highlights,
        )

    def _yoy(self, comp: SeasonComparison) -> CommentarySection:
        improved, regressed, stable = count_yoy_improvements(
            comp.deltas, COMPARE_KEYS, LOWER_IS_BETTER, stable_threshold=0.015
        )
        if improved > regressed + 1:
            verdict = "较上赛季明显进步"
        elif regressed > improved + 1:
            verdict = "较上赛季明显退步"
        elif improved > regressed:
            verdict = "较上赛季略有进步"
        elif regressed > improved:
            verdict = "较上赛季略有退步"
        else:
            verdict = "与上赛季进攻表现基本持平"

        paragraphs = [
            f"本赛季 {comp.games_current} 场 vs 上赛季 {comp.games_last} 场，"
            f"加权权重 {int(comp.weight_current * 100)}% / {int(comp.weight_last * 100)}%。"
            f"共 {improved} 项改善、{regressed} 项退步。",
        ]
        if "ops" in comp.deltas:
            d = comp.deltas["ops"]
            if d > 0.05:
                paragraphs.append(
                    f"OPS 由 {comp.last_rates['ops']} 升至 {comp.current_rates['ops']}，进攻贡献提升。"
                )
            elif d < -0.05:
                paragraphs.append(
                    f"OPS 由 {comp.last_rates['ops']} 降至 {comp.current_rates['ops']}，需调整打击策略。"
                )

        highlights = []
        for key in COMPARE_KEYS:
            if key not in comp.deltas:
                continue
            delta = comp.deltas[key]
            tag = "↑" if ((delta > 0 and key not in LOWER_IS_BETTER) or (delta < 0 and key in LOWER_IS_BETTER)) else (
                "↓" if abs(delta) >= 0.015 else "→"
            )
            highlights.append(
                f"{LABELS[key]}：{comp.last_rates[key]} → {comp.current_rates[key]} {tag}"
            )

        return CommentarySection(
            title="对比上赛季",
            verdict=verdict,
            summary=f"{improved} 进 / {regressed} 退 / {stable} 平",
            paragraphs=paragraphs,
            highlights=highlights[:7],
        )

    def _last5(self, l5: dict, season: dict, status_key: str) -> CommentarySection:
        deltas = {k: l5[k] - season[k] for k in ("ops", "avg", "obp", "slg", "k_pct") if k in l5 and k in season}
        improved, regressed, _ = count_yoy_improvements(deltas, tuple(deltas.keys()), LOWER_IS_BETTER, stable_threshold=0.02)

        if improved >= 2 and regressed == 0:
            verdict = "近五场打击状态上升"
        elif regressed >= 2 and improved == 0:
            verdict = "近五场打击状态下降"
        elif improved > regressed:
            verdict = "近五场打击状态小幅上升"
        elif regressed > improved:
            verdict = "近五场打击状态小幅下降"
        else:
            verdict = "近五场与本赛季整体相当"

        paragraphs = [
            f"近五场 {l5['pa']} 打席：OPS {l5['ops']}、AVG {l5['avg']}。"
            f"对比本赛季 OPS {season['ops']}（差 {deltas.get('ops', 0):+.3f}）。",
            STATUS_LABELS.get(status_key, ""),
        ]
        if deltas.get("ops", 0) > 0.08:
            paragraphs.insert(1, "近五场进攻效率明显高于赛季平均，短期手感火热。")
        elif deltas.get("ops", 0) < -0.08:
            paragraphs.insert(1, "近五场进攻效率低于赛季平均，需关注调整。")

        return CommentarySection(
            title="近五场趋势",
            verdict=verdict,
            summary=f"近五场 OPS {l5['ops']} vs 赛季 {season['ops']}",
            paragraphs=paragraphs,
            highlights=[
                f"OPS：{l5['ops']} vs {season['ops']}",
                f"AVG：{l5['avg']} vs {season['avg']}",
                f"K%：{l5['k_pct']}% vs {season['k_pct']}%",
            ],
        )

    def _conclusion(self, curr, yoy, l5, status_key) -> str:
        parts = ["综合建议："]
        if yoy and "进步" in yoy.verdict:
            parts.append("延续上赛季以来的进攻改善；")
        elif yoy and "退步" in yoy.verdict:
            parts.append("针对 OPS/三振等退步项进行打击训练；")
        if status_key in ("hot", "warm"):
            parts.append("近五场势头良好，可保持当前打击节奏。")
        elif status_key in ("cold", "cool"):
            parts.append("近五场有所下滑，建议复盘选球与挥棒。")
        return "".join(parts)

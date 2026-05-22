"""守备员文字点评。"""

from __future__ import annotations

from eval_common.grading import STATUS_LABELS, count_yoy_improvements
from eval_common.models import CommentarySection, DimensionScore, PitcherCommentary, SeasonComparison

from .benchmarks import COMPARE_KEYS, LABELS, LAST5_COMPARE_KEYS, LOWER_IS_BETTER, RATE_BENCHMARKS
from .models import FielderSeasonStats


class FielderCommentaryBuilder:
    def build(self, **kwargs) -> PitcherCommentary:
        name = kwargs["name"]
        curr_sec = self._current(kwargs["curr_rates"], kwargs["dimensions"], kwargs["current"]) if kwargs.get("curr_rates") else None
        yoy_sec = self._yoy(kwargs["season_comp"]) if kwargs.get("season_comp") else None
        l5_sec = self._last5(kwargs["last5_rates"], kwargs["curr_rates"], kwargs["status_key"]) if kwargs.get("last5_rates") and kwargs.get("curr_rates") else None

        overview = (
            f"{name} 守备综合 {kwargs['overall_score']} 分（{kwargs['overall_grade']}），"
            f"「{kwargs['level_label']}」。"
        )
        for sec in (curr_sec, yoy_sec, l5_sec):
            if sec:
                overview += sec.verdict + "。"

        return PitcherCommentary(
            overview=overview,
            current_season=curr_sec,
            season_comparison=yoy_sec,
            last5_trend=l5_sec,
            conclusion=self._conclusion(yoy_sec, l5_sec, kwargs["status_key"]),
        )

    def _current(self, d, dimensions, season) -> CommentarySection:
        games = season.games if season else 0
        avg = sum(x.score for x in dimensions) / len(dimensions)
        verdict = (
            "本赛季守备表现优秀" if avg >= 80 else
            "本赛季守备表现良好" if avg >= 65 else
            "本赛季守备中规中矩" if avg >= 50 else
            "本赛季守备偏弱"
        )
        pos = d.get("position", "—")
        paragraphs = [
            f"本赛季 {games} 场、守备 {d['inn']} 局（{pos}）："
            f"FPCT {d['fpct']}，失误率 {d['err_rate']}%，RF9 {d['rf9']}，"
            f"PO {d['po']} / A {d['a']} / E {d['e']} / DP {d['dp']}。",
        ]
        if d["fpct"] >= RATE_BENCHMARKS["fpct"]["elite"]:
            paragraphs.append("守备率极高，手套可靠性强。")
        if d["err_rate"] > RATE_BENCHMARKS["err_rate"]["avg"]:
            paragraphs.append("失误偏多，可能影响球队防守回合。")
        if "drs" in d and d["drs"] >= RATE_BENCHMARKS["drs"]["good"]:
            paragraphs.append(f"DRS {d['drs']} 显示对球队防守有显著正向贡献。")

        return CommentarySection(
            title="本赛季守备表现",
            verdict=verdict,
            summary=f"FPCT {d['fpct']} · RF9 {d['rf9']} · 均分 {avg:.0f}",
            paragraphs=paragraphs,
            highlights=[
                f"守备率 {d['fpct']}",
                f"失误率 {d['err_rate']}%",
                f"守备指数 RF9 {d['rf9']}",
            ],
        )

    def _yoy(self, comp: SeasonComparison) -> CommentarySection:
        imp, reg, st = count_yoy_improvements(comp.deltas, COMPARE_KEYS, LOWER_IS_BETTER, stable_threshold=0.2)
        verdict = (
            "较上赛季守备明显进步" if imp > reg + 1 else
            "较上赛季守备退步" if reg > imp + 1 else
            "较上赛季守备略有进步" if imp > reg else
            "较上赛季守备略有退步" if reg > imp else
            "与上赛季守备基本持平"
        )
        paragraphs = [
            f"本赛季 {comp.games_current} 场 vs 上赛季 {comp.games_last} 场。"
            f"{imp} 项改善、{reg} 项退步。",
        ]
        if "fpct" in comp.deltas and comp.deltas["fpct"] > 0.003:
            paragraphs.append("守备率提升，处理机会更稳定。")
        if "err_rate" in comp.deltas and comp.deltas["err_rate"] < -0.5:
            paragraphs.append("失误率下降，防守可靠性增强。")

        highlights = []
        for key in COMPARE_KEYS:
            if key not in comp.deltas:
                continue
            highlights.append(
                f"{LABELS.get(key, key)}：{comp.last_rates[key]} → {comp.current_rates[key]}"
            )

        return CommentarySection(
            title="对比上赛季",
            verdict=verdict,
            summary=f"{imp} 进 / {reg} 退 / {st} 平",
            paragraphs=paragraphs,
            highlights=highlights[:6],
        )

    def _last5(self, l5, season, status_key) -> CommentarySection:
        deltas = {k: l5[k] - season[k] for k in LAST5_COMPARE_KEYS if k in l5 and k in season}
        imp, reg, _ = count_yoy_improvements(deltas, tuple(deltas.keys()), LOWER_IS_BETTER, stable_threshold=0.25)
        verdict = (
            "近五场守备状态上升" if imp > reg else
            "近五场守备状态下降" if reg > imp else
            "近五场守备与赛季相当"
        )
        return CommentarySection(
            title="近五场趋势",
            verdict=verdict,
            summary=f"FPCT {l5['fpct']} vs 赛季 {season['fpct']}",
            paragraphs=[
                f"近五场：FPCT {l5['fpct']}、失误率 {l5['err_rate']}%、RF9 {l5['rf9']}。",
                f"对比本赛季 FPCT {season['fpct']}。{STATUS_LABELS.get(status_key, '')}",
            ],
            highlights=[f"失误率：{l5['err_rate']}% vs {season['err_rate']}%"],
        )

    def _conclusion(self, yoy, l5, status_key) -> str:
        parts = ["综合建议："]
        if yoy and "进步" in yoy.verdict:
            parts.append("保持上赛季以来的守备改进；")
        elif yoy and "退步" in yoy.verdict:
            parts.append("加强传接与站位训练；")
        if status_key in ("hot", "warm"):
            parts.append("近五场守备手感好，维持当前节奏。")
        elif status_key in ("cold", "cool"):
            parts.append("近五场守备下滑，建议复盘站位与节奏。")
        return "".join(parts)

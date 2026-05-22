"""结构化文字点评生成。"""

from __future__ import annotations

from dataclasses import dataclass, field

from .benchmarks import RATE_BENCHMARKS, STATUS_LABELS
from .models import DimensionScore, SeasonComparison, SeasonStats


@dataclass
class CommentarySection:
    """单段点评。"""

    title: str
    verdict: str  # 一句话结论，如「表现优秀」「较上赛季进步」「状态上升」
    summary: str  # 摘要
    paragraphs: list[str] = field(default_factory=list)
    highlights: list[str] = field(default_factory=list)  # 关键数据要点


@dataclass
class PitcherCommentary:
    """完整文字测评。"""

    overview: str
    current_season: CommentarySection | None = None
    season_comparison: CommentarySection | None = None
    last5_trend: CommentarySection | None = None
    conclusion: str = ""


# 指标中文名
LABELS = {
    "era": "ERA",
    "fip": "FIP",
    "whip": "WHIP",
    "k9": "K/9",
    "bb9": "BB/9",
    "hr9": "HR/9",
    "k_bb": "K/BB",
    "k_pct": "K%",
}


def _tier(value: float, key: str, *, higher_better: bool) -> str:
    b = RATE_BENCHMARKS[key]
    if higher_better:
        if value >= b["elite"]:
            return "顶尖"
        if value >= b["good"]:
            return "优秀"
        if value >= b["avg"]:
            return "联盟平均"
        if value >= b["poor"]:
            return "偏弱"
        return "较差"
    if value <= b["elite"]:
        return "顶尖"
    if value <= b["good"]:
        return "优秀"
    if value <= b["avg"]:
        return "联盟平均"
    if value <= b["poor"]:
        return "偏弱"
    return "较差"


def _count_yoy_improvements(deltas: dict) -> tuple[int, int, int]:
    """统计进步/退步/持平项数。delta = 本赛季 - 上赛季。"""
    improved = regressed = stable = 0
    lower_better = {"era", "fip", "whip", "bb9", "hr9", "bb_pct"}
    for key in ("era", "fip", "whip", "k9", "bb9", "k_bb"):
        if key not in deltas:
            continue
        d = deltas[key]
        if abs(d) < 0.08:
            stable += 1
            continue
        if key in lower_better:
            if d < 0:
                improved += 1
            else:
                regressed += 1
        else:
            if d > 0:
                improved += 1
            else:
                regressed += 1
    return improved, regressed, stable


class CommentaryBuilder:
    """基于数据生成三段式测评文案。"""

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
        current: SeasonStats | None,
    ) -> PitcherCommentary:
        current_sec = (
            self._current_season(curr_rates, dimensions, current)
            if curr_rates
            else None
        )
        yoy_sec = (
            self._season_comparison(season_comp)
            if season_comp and curr_rates and last_rates
            else None
        )
        last5_sec = (
            self._last5_trend(last5_rates, curr_rates, status_key)
            if last5_rates and curr_rates
            else None
        )

        overview = self._overview(
            name, overall_score, overall_grade, level_label,
            current_sec, yoy_sec, last5_sec,
        )
        conclusion = self._conclusion(current_sec, yoy_sec, last5_sec, status_key)

        return PitcherCommentary(
            overview=overview,
            current_season=current_sec,
            season_comparison=yoy_sec,
            last5_trend=last5_sec,
            conclusion=conclusion,
        )

    def _overview(
        self,
        name: str,
        score: float,
        grade: str,
        level: str,
        current: CommentarySection | None,
        yoy: CommentarySection | None,
        last5: CommentarySection | None,
    ) -> str:
        parts = [
            f"{name} 综合评分 {score} 分（{grade} 级），能力定位约为「{level}」。"
        ]
        if current:
            parts.append(current.verdict + "。")
        if yoy:
            parts.append(yoy.verdict + "。")
        if last5:
            parts.append(last5.verdict + "。")
        return "".join(parts)

    def _current_season(
        self,
        rates: dict,
        dimensions: list[DimensionScore],
        season: SeasonStats | None,
    ) -> CommentarySection:
        era_t = _tier(rates["era"], "era", higher_better=False)
        k9_t = _tier(rates["k9"], "k9", higher_better=True)
        bb9_t = _tier(rates["bb9"], "bb9", higher_better=False)
        whip_t = _tier(rates["whip"], "whip", higher_better=False)

        games = season.games if season else 0
        ip = rates["ip"]

        # 总评 verdict
        avg_dim = sum(d.score for d in dimensions) / len(dimensions)
        if avg_dim >= 80:
            verdict = "本赛季整体表现优秀"
        elif avg_dim >= 65:
            verdict = "本赛季表现良好，具备稳定先发水准"
        elif avg_dim >= 50:
            verdict = "本赛季表现中规中矩，仍有提升空间"
        else:
            verdict = "本赛季表现偏弱，多项指标低于联盟平均"

        paragraphs = [
            (
                f"本赛季已投 {ip} 局（{games} 场），ERA {rates['era']}（{era_t}），"
                f"WHIP {rates['whip']}（{whip_t}），FIP {rates['fip']}。"
                f"三振面 K/9 为 {rates['k9']}（{k9_t}），保送 BB/9 为 {rates['bb9']}（{bb9_t}），"
                f"K/BB 为 {rates['k_bb']}。"
            ),
        ]

        strengths: list[str] = []
        weaknesses: list[str] = []

        if rates["era"] <= RATE_BENCHMARKS["era"]["good"]:
            strengths.append(f"自责分控制出色（ERA {rates['era']}）")
        elif rates["era"] >= RATE_BENCHMARKS["era"]["poor"]:
            weaknesses.append(f"失分率偏高（ERA {rates['era']}）")

        if rates["k9"] >= RATE_BENCHMARKS["k9"]["good"]:
            strengths.append(f"三振压制力强（K/9 {rates['k9']}）")
        elif rates["k9"] < RATE_BENCHMARKS["k9"]["avg"]:
            weaknesses.append(f"缺乏三振能力（K/9 {rates['k9']}）")

        if rates["bb9"] <= RATE_BENCHMARKS["bb9"]["good"]:
            strengths.append(f"控球精准（BB/9 {rates['bb9']}）")
        elif rates["bb9"] > RATE_BENCHMARKS["bb9"]["avg"]:
            weaknesses.append(f"保送偏多（BB/9 {rates['bb9']}）")

        if rates["fip"] < rates["era"] - 0.4:
            paragraphs.append(
                "FIP 明显低于 ERA，说明部分失分可能来自防守或运气因素，"
                "真实投球表现优于账面失分。"
            )
        elif rates["fip"] > rates["era"] + 0.4:
            paragraphs.append(
                "ERA 优于 FIP，账面失分偏少，需警惕后续回归风险。"
            )

        if rates["k9"] >= RATE_BENCHMARKS["k9"]["good"] and rates["bb9"] > RATE_BENCHMARKS["bb9"]["avg"]:
            paragraphs.append(
                "属于「高 K、高 BB」型投手：能靠三振解决打者，但保送会抬高局数与失分风险。"
            )

        best = max(dimensions, key=lambda x: x.score)
        worst = min(dimensions, key=lambda x: x.score)
        if best.score - worst.score >= 20:
            paragraphs.append(
                f"能力结构：最强项为「{best.name.split('(')[0].strip()}」（{best.grade}），"
                f"最弱项为「{worst.name.split('(')[0].strip()}」（{worst.grade}），存在明显长短板。"
            )

        highlights = []
        if strengths:
            highlights.append("优势：" + "；".join(strengths))
        if weaknesses:
            highlights.append("待改善：" + "；".join(weaknesses))

        summary = (
            f"ERA {rates['era']} / WHIP {rates['whip']} / K/9 {rates['k9']}，"
            f"综合维度均分 {avg_dim:.0f}。"
        )

        return CommentarySection(
            title="本赛季表现",
            verdict=verdict,
            summary=summary,
            paragraphs=paragraphs,
            highlights=highlights,
        )

    def _season_comparison(self, comp: SeasonComparison) -> CommentarySection:
        d = comp.deltas
        improved, regressed, stable = _count_yoy_improvements(d)

        if improved > regressed + 1:
            verdict = "较上赛季明显进步"
        elif regressed > improved + 1:
            verdict = "较上赛季有所退步"
        elif improved > regressed:
            verdict = "较上赛季略有进步"
        elif regressed > improved:
            verdict = "较上赛季略有退步"
        else:
            verdict = "与上赛季整体持平"

        paragraphs = [
            (
                f"本赛季 {comp.games_current} 场 vs 上赛季 {comp.games_last} 场。"
                f"在场次加权对比下（本赛季权重 {int(comp.weight_current * 100)}%），"
                f"共 {improved} 项指标改善、{regressed} 项退步、{stable} 项基本持平。"
            ),
        ]

        # ERA / FIP 核心叙事
        if "era" in d:
            era_d = d["era"]
            curr, last = comp.current_rates["era"], comp.last_rates["era"]
            if era_d < -0.3:
                paragraphs.append(
                    f"防失分显著进步：ERA 从上赛季 {last} 降至本赛季 {curr}（{era_d:+.2f}），"
                    "是整体评价提升的主要驱动。"
                )
            elif era_d > 0.3:
                paragraphs.append(
                    f"防失分有所恶化：ERA 从上赛季 {last} 升至本赛季 {curr}（{era_d:+.2f}），"
                    "需关注配球质量与体能分配。"
                )
            else:
                paragraphs.append(
                    f"ERA 与上赛季接近（{last} → {curr}），防失分稳定性保持。"
                )

        if "k9" in d:
            k9_d = d["k9"]
            if k9_d > 0.5:
                paragraphs.append(
                    f"三振能力增强：K/9 由 {comp.last_rates['k9']} 升至 {comp.current_rates['k9']}，"
                    "压制力较上赛季更强。"
                )
            elif k9_d < -0.5:
                paragraphs.append(
                    f"三振能力下滑：K/9 由 {comp.last_rates['k9']} 降至 {comp.current_rates['k9']}，"
                    "可能受球速、配球或对手调整影响。"
                )

        if "bb9" in d:
            bb9_d = d["bb9"]
            if bb9_d < -0.3:
                paragraphs.append(
                    f"控球进步：BB/9 由 {comp.last_rates['bb9']} 降至 {comp.current_rates['bb9']}。"
                )
            elif bb9_d > 0.3:
                paragraphs.append(
                    f"保送增多：BB/9 由 {comp.last_rates['bb9']} 升至 {comp.current_rates['bb9']}，"
                    "首球率与两球后配球需加强。"
                )

        if comp.weight_current < 0.4:
            paragraphs.append(
                f"提示：本赛季仅 {comp.games_current} 场，样本尚小，"
                "与上赛季对比时以上赛季数据权重较高，结论随赛季推进可能变化。"
            )

        highlights = []
        for key in ("era", "fip", "whip", "k9", "bb9", "k_bb"):
            if key not in d:
                continue
            label = LABELS.get(key, key)
            delta = d[key]
            curr_v = comp.current_rates[key]
            last_v = comp.last_rates[key]
            lower = key in {"era", "fip", "whip", "bb9", "hr9"}
            if abs(delta) < 0.08:
                tag = "持平"
            elif (delta < 0 and lower) or (delta > 0 and not lower):
                tag = "↑进步"
            else:
                tag = "↓退步"
            highlights.append(f"{label}：{last_v} → {curr_v}（{delta:+.2f}）{tag}")

        summary = f"{verdict}（{improved} 进 / {regressed} 退 / {stable} 平）"

        return CommentarySection(
            title="对比上赛季",
            verdict=verdict,
            summary=summary,
            paragraphs=paragraphs,
            highlights=highlights,
        )

    def _last5_trend(
        self,
        last5: dict,
        season: dict,
        status_key: str,
    ) -> CommentarySection:
        deltas = {
            "era": round(last5["era"] - season["era"], 2),
            "fip": round(last5["fip"] - season["fip"], 2),
            "whip": round(last5["whip"] - season["whip"], 3),
            "k9": round(last5["k9"] - season["k9"], 2),
            "bb9": round(last5["bb9"] - season["bb9"], 2),
        }
        improved, regressed, _ = _count_yoy_improvements(deltas)

        trend_map = {
            "hot": ("状态上升", "近五场明显优于本赛季整体"),
            "warm": ("状态向好", "近五场略优于本赛季整体"),
            "stable": ("状态稳定", "近五场与本赛季整体相当"),
            "cool": ("状态回落", "近五场略差于本赛季整体"),
            "cold": ("状态下降", "近五场明显差于本赛季整体"),
            "unknown": ("状态未知", "缺少近五场数据"),
        }
        verdict, trend_phrase = trend_map.get(status_key, trend_map["stable"])

        if improved > regressed + 1:
            verdict = "近五场状态上升"
        elif regressed > improved + 1:
            verdict = "近五场状态下降"
        elif improved > regressed:
            verdict = "近五场状态小幅上升"
        elif regressed > improved:
            verdict = "近五场状态小幅下降"

        paragraphs = [
            (
                f"近五场共 {last5['ip']} 局，ERA {last5['era']}、WHIP {last5['whip']}、"
                f"K/9 {last5['k9']}、BB/9 {last5['bb9']}。"
                f"对比本赛季整体（ERA {season['era']}、K/9 {season['k9']}），"
                f"{trend_phrase}。"
            ),
        ]

        era_d = deltas["era"]
        if era_d < -0.8:
            paragraphs.append(
                f"近五场 ERA 比本赛季低 {abs(era_d):.2f}，短期投球状态出色，"
                "教练组可维持现有配球与节奏。"
            )
        elif era_d > 1.0:
            paragraphs.append(
                f"近五场 ERA 比本赛季高 {era_d:.2f}，近期失分偏多，"
                "建议检查配球序列、体能恢复与对手针对性调整。"
            )
        else:
            paragraphs.append("近五场失分率与本赛季整体接近，表现较为连贯。")

        k9_d = deltas["k9"]
        if k9_d > 1.0:
            paragraphs.append(
                f"近五场 K/9（{last5['k9']}）高于本赛季（{season['k9']}），"
                "近期三振压制力有提升。"
            )
        elif k9_d < -1.0:
            paragraphs.append(
                f"近五场 K/9（{last5['k9']}）低于本赛季（{season['k9']}），"
                "近期进入打者的方式可能偏保守或球威略降。"
            )

        bb9_d = deltas["bb9"]
        if bb9_d < -0.5:
            paragraphs.append("近五场保送率下降，控球较本赛季更稳。")
        elif bb9_d > 0.6:
            paragraphs.append("近五场保送率上升，近期首球与两球后配球需收紧。")

        status_label = STATUS_LABELS.get(status_key, "")
        if status_label:
            paragraphs.append(f"系统判定：{status_label}。")

        highlights = []
        for key in ("era", "whip", "k9", "bb9", "fip"):
            if key not in deltas:
                continue
            label = LABELS[key]
            delta = deltas[key]
            l5, sea = last5[key], season[key]
            lower = key in {"era", "fip", "whip", "bb9"}
            if abs(delta) < 0.1:
                tag = "→ 持平"
            elif (delta < 0 and lower) or (delta > 0 and not lower):
                tag = "↑ 优于赛季"
            else:
                tag = "↓ 差于赛季"
            highlights.append(f"{label}：近五场 {l5} vs 赛季 {sea} {tag}")

        summary = (
            f"近五场 ERA {last5['era']} vs 赛季 {season['era']}（{era_d:+.2f}）；"
            f"{improved} 项优于赛季、{regressed} 项差于赛季。"
        )

        return CommentarySection(
            title="近五场趋势",
            verdict=verdict,
            summary=summary,
            paragraphs=paragraphs,
            highlights=highlights,
        )

    def _conclusion(
        self,
        current: CommentarySection | None,
        yoy: CommentarySection | None,
        last5: CommentarySection | None,
        status_key: str,
    ) -> str:
        parts: list[str] = ["综合建议："]

        if current:
            if "优秀" in current.verdict or "良好" in current.verdict:
                parts.append("维持本赛季配球与节奏；")
            elif "偏弱" in current.verdict:
                parts.append("本赛季需优先改善失分率与控球；")

        if yoy:
            if "进步" in yoy.verdict:
                parts.append("延续较上赛季的积极变化；")
            elif "退步" in yoy.verdict:
                parts.append("针对退步指标（尤其 ERA/保送）做针对性调整；")

        if last5:
            if status_key in ("hot", "warm"):
                parts.append("近五场势头良好，可适当延续近期成功配球。")
            elif status_key in ("cold", "cool"):
                parts.append("近五场有所下滑，建议复盘最近先发配球与体能状况。")
            else:
                parts.append("近期表现与赛季整体一致，保持稳定性即可。")
        elif status_key == "unknown":
            parts.append("补充近五场数据后可更准确判断短期状态。")

        return "".join(parts)

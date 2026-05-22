"""击球员指标推算。"""

from __future__ import annotations

from .models import BatterStatsBlock


def compute_batter_rates(block: BatterStatsBlock) -> dict:
    if block.ab <= 0 and block.pa <= 0:
        raise ValueError("打席 PA 或 打数 AB 必须大于 0")

    ab = max(block.ab, 1)
    pa = max(block.pa, ab + block.bb + block.hbp + block.sf) if block.pa <= 0 else block.pa

    singles = max(0, block.h - block.doubles - block.triples - block.hr)
    avg = block.avg if block.avg is not None else block.h / ab

    obp_denom = ab + block.bb + block.hbp + block.sf
    obp = block.obp if block.obp is not None else (
        (block.h + block.bb + block.hbp) / obp_denom if obp_denom > 0 else 0
    )

    slg = block.slg if block.slg is not None else (
        (singles + 2 * block.doubles + 3 * block.triples + 4 * block.hr) / ab
    )
    ops = block.ops if block.ops is not None else obp + slg
    iso = slg - avg
    k_pct = (block.so / pa * 100) if pa > 0 else 0
    bb_pct = (block.bb / pa * 100) if pa > 0 else 0
    hr_pct = (block.hr / pa * 100) if pa > 0 else 0
    bb_k = block.bb / block.so if block.so > 0 else float(block.bb)

    return {
        "pa": pa,
        "ab": ab,
        "avg": round(avg, 3),
        "obp": round(obp, 3),
        "slg": round(slg, 3),
        "ops": round(ops, 3),
        "iso": round(iso, 3),
        "k_pct": round(k_pct, 1),
        "bb_pct": round(bb_pct, 1),
        "hr_pct": round(hr_pct, 1),
        "bb_k": round(bb_k, 2),
        "rbi": block.rbi,
        "r": block.r,
        "sb": block.sb,
    }

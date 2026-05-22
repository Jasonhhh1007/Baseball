"""守备指标推算。"""

from __future__ import annotations

from .models import FielderStatsBlock, FielderSeasonStats


def compute_fielder_rates(block: FielderStatsBlock, games: int = 0) -> dict:
    chances = block.po + block.a + block.e
    if chances <= 0 and block.inn <= 0:
        raise ValueError("请填写守备机会 (PO/A/E) 或守备局数 INN")

    fpct = block.fpct
    if fpct is None:
        fpct = (block.po + block.a) / chances if chances > 0 else 0.0

    err_rate = (block.e / chances * 100) if chances > 0 else 0.0
    inn = block.inn if block.inn > 0 else max(games * 8, 1)
    rf9 = (block.po + block.a) * 9 / inn
    dp_rate = (block.dp / chances * 100) if chances > 0 else 0.0
    g = games if games > 0 else max(1, int(inn / 8))
    chances_per_g = chances / g

    rates = {
        "inn": round(inn, 1),
        "po": block.po,
        "a": block.a,
        "e": block.e,
        "dp": block.dp,
        "chances": chances,
        "fpct": round(fpct, 4),
        "err_rate": round(err_rate, 2),
        "rf9": round(rf9, 2),
        "dp_rate": round(dp_rate, 2),
        "chances_per_g": round(chances_per_g, 2),
        "position": block.position or "—",
    }
    if block.drs is not None:
        rates["drs"] = round(block.drs, 1)
    if block.oaa is not None:
        rates["oaa"] = round(block.oaa, 1)
    return rates

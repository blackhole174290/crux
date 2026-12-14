"""Critical k* の探索と、各係数の反転値・非成立確率の上界（設計書 原則5）。

係数 i の区間を [m_i ÷ GSD_i^k, m_i × GSD_i^k] とし、全係数を同じ k で広げたとき
初めて反例が出る k を k* とする。GSD^k は一般に無理数なので、Lean に渡す区間は
成立側を外向き、反例側を内向きに有理数へ丸める（`rational_bounds`）。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction

from .baseline import Bounds, check
from .model import Claim, Factor, FactorKey

# 有理数へ丸めるときの格子（分母）。外向き・内向きの向きさえ守れば値は任意
_DEN = 10**9


def _round(x: float, up: bool) -> Fraction:
    # float の誤差を吸収するため、相対 1e-12 だけ丸める方向へ余分にずらす
    x = x * (1 + 1e-12) if (x >= 0) == up else x * (1 - 1e-12)
    f = Fraction(x).limit_denominator(_DEN * 10)
    n = f * _DEN
    return Fraction(math.ceil(n) if up else math.floor(n), _DEN)


def rational_bounds(factors: dict[FactorKey, Factor], k: float, outward: bool) -> Bounds:
    """k に対応する区間を有理数で返す。outward=True なら外向き（成立定理用）、
    False なら内向き（反例定理用）に丸める。"""
    out: Bounds = {}
    for key, f in factors.items():
        m, g = float(f.gmean), float(f.gsd)
        # 負の係数（土壌への炭素貯留など）では、÷GSD^k と ×GSD^k の大小が入れ替わる
        lo_f, hi_f = sorted((m / g**k, m * g**k))
        if outward:
            out[key] = (_round(lo_f, up=False), _round(hi_f, up=True))
        else:
            out[key] = (_round(lo_f, up=True), _round(hi_f, up=False))
    return out


@dataclass
class KStar:
    k_lo: float  # この k では成立（外向き丸め）
    k_hi: float | None  # この k では反例あり（内向き丸め）。None は k_max まで成立
    note: str


def critical_k(
    claim: Claim,
    factors: dict[FactorKey, Factor],
    k_max: float = 10.0,
    tol: float = 1e-3,
) -> KStar:
    """二分探索で k_lo < k* ≤ k_hi を求める。"""

    def holds(k: float, outward: bool) -> bool:
        return check(claim, rational_bounds(factors, k, outward)).holds

    if not holds(0.0, outward=False):
        return KStar(0.0, 0.0, "点推定の時点で成立しない")
    if holds(k_max, outward=True):
        return KStar(k_max, None, f"k = {k_max} まで成立")
    lo, hi = 0.0, k_max
    while hi - lo > tol:
        mid = (lo + hi) / 2
        if holds(mid, outward=True):
            lo = mid
        else:
            hi = mid
    return KStar(lo, hi, "")


def reversal_values(
    claim: Claim, factors: dict[FactorKey, Factor]
) -> dict[FactorKey, Fraction]:
    """他の係数を幾何平均に固定したとき、その係数がいくらで結論が反転するか。

    穴は下限（既定 0）に置く。上から押さえられない穴がある場合は空を返す。
    """
    du = claim.delta_uses()
    dh = claim.delta_holes()
    if any(d > 0 for d in dh.values()):
        return {}
    hole_part = sum(
        (claim.hole_lower.get(h, Fraction(0)) * d for h, d in dh.items() if d != 0),
        Fraction(0),
    )
    point = {k: factors[k].gmean * d for k, d in du.items() if d != 0}
    total = sum(point.values(), Fraction(0)) + hole_part
    out: dict[FactorKey, Fraction] = {}
    for k, d in du.items():
        if d == 0:
            continue
        rest = total - point[k]
        out[k] = -rest / d  # rest + q_k * d = 0
    return out


def failure_bound(n_used: int, k: float) -> float:
    """片側境界を n_used 個使ったときの非成立確率の上界（条件付き、和集合上界）。

    対数正規の片側非被覆確率は 1 − Φ(k) = erfc(k / √2) / 2。
    """
    return n_used * 0.5 * math.erfc(k / math.sqrt(2))

"""`fractions` による比較実装。

係数ごとの区間（上限・下限）が与えられたとき、Δ = E_A − E_B の上界を求め、
上界 < 0 ならクレームは成立とする。どの片側境界を使ったか、何が相殺されたか、
どの穴が結論を脅かすかも返す。Lean 版と符号が一致することを CI で確かめる。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction

from .model import Claim, FactorKey

Bounds = dict[FactorKey, tuple[Fraction, Fraction]]


@dataclass
class Result:
    holds: bool
    # Δ の上界。穴が上から押さえられないときは None
    delta_upper: Fraction | None
    # 証明に使った片側境界：(係数キー, "ub" または "lb")
    used_bounds: list[tuple[FactorKey, str]] = field(default_factory=list)
    # 活動量差がゼロで、結論に影響しない係数
    cancelled: list[FactorKey] = field(default_factory=list)
    # 下限の仮定を使った穴（下限 0 の既定値も明示仮定として載せる）
    hole_assumptions: list[str] = field(default_factory=list)
    # 活動量差が正で、上限がないため結論を脅かす穴
    threatening_holes: list[str] = field(default_factory=list)


def check(claim: Claim, bounds: Bounds) -> Result:
    """区間 `bounds` の下でクレームが成り立つかを判定する。"""
    upper = Fraction(0)
    res = Result(holds=False, delta_upper=None)

    for key, d in sorted(claim.delta_uses().items(), key=lambda kv: repr(kv[0])):
        if d == 0:
            res.cancelled.append(key)
            continue
        lo, hi = bounds[key]
        if d > 0:  # A の方が多く使う → 係数の上限で押さえる
            upper += hi * d
            res.used_bounds.append((key, "ub"))
        else:  # A の方が少ない → 係数の下限で押さえる
            upper += lo * d
            res.used_bounds.append((key, "lb"))

    for h, d in sorted(claim.delta_holes().items()):
        if d == 0:
            continue
        if d > 0:
            res.threatening_holes.append(h)
        else:
            low = claim.hole_lower.get(h, Fraction(0))
            upper += low * d
            res.hole_assumptions.append(h)

    if res.threatening_holes:
        return res
    res.delta_upper = upper
    res.holds = upper < 0
    return res


@dataclass
class HoleBudget:
    # 脅かす穴をすべて 0 と置いたときの余裕（-Δ の上界）。正なら穴の寄与がこの値未満で成立
    margin: Fraction
    # 脅かす穴ごとの活動量差（A の方が多く使う量、穴の単位で）
    delta: dict[str, Fraction]
    # その穴だけが非ゼロのとき、穴の係数がこの値未満なら成立する（設計書 原則4の条件つき定理）
    threshold: dict[str, Fraction]


def hole_budget(claim: Claim, bounds: Bounds) -> HoleBudget:
    """脅かす穴（A の方が多く使う穴）を除いた部分の余裕と、穴ごとの反転値を返す。"""
    upper = Fraction(0)
    for key, d in claim.delta_uses().items():
        if d == 0:
            continue
        lo, hi = bounds[key]
        upper += hi * d if d > 0 else lo * d
    delta: dict[str, Fraction] = {}
    for h, d in claim.delta_holes().items():
        if d > 0:
            delta[h] = d
        elif d < 0:
            upper += claim.hole_lower.get(h, Fraction(0)) * d
    margin = -upper
    return HoleBudget(margin, delta, {h: margin / d for h, d in delta.items()})

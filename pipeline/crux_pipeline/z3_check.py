"""Z3 による比較実装（技術ゲートでの比較相手）。

「区間内に E_A ≥ E_B となる点があるか」を Z3 に聞き、unsat ならクレームは成立。
unsat core から、成立に使われた片側境界を取り出す。z3-solver は任意依存。
"""

from __future__ import annotations

from fractions import Fraction

from .baseline import Bounds
from .model import Claim, FactorKey


def check_z3(claim: Claim, bounds: Bounds) -> tuple[bool, list[str]]:
    """(成立するか, unsat core に入った境界の名前) を返す。"""
    import z3

    def val(x: Fraction) -> z3.ArithRef:
        return z3.RealVal(f"{x.numerator}/{x.denominator}")

    s = z3.Solver()
    s.set(unsat_core=True)
    q: dict[FactorKey, z3.ArithRef] = {}
    delta = val(Fraction(0))
    for i, (key, d) in enumerate(sorted(claim.delta_uses().items(), key=lambda kv: repr(kv[0]))):
        if d == 0:
            continue
        q[key] = z3.Real(f"q{i}")
        lo, hi = bounds[key]
        s.assert_and_track(q[key] >= val(lo), f"lb:{key.source_id}")
        s.assert_and_track(q[key] <= val(hi), f"ub:{key.source_id}")
        delta = delta + q[key] * val(d)
    for j, (h, d) in enumerate(sorted(claim.delta_holes().items())):
        if d == 0:
            continue
        v = z3.Real(f"h{j}")
        low = claim.hole_lower.get(h, Fraction(0))
        s.assert_and_track(v >= val(low), f"hole_lb:{h}")
        delta = delta + v * val(d)
    s.add(delta >= 0)  # 反例を探す
    if s.check() == z3.unsat:
        return True, sorted(str(c) for c in s.unsat_core())
    return False, []

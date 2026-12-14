"""Lean の Crux.Core.Example と同じ例（数値は説明用の仮値）でのテスト。"""

import math
from fractions import Fraction as F

import pytest

from crux_pipeline.baseline import check
from crux_pipeline.kstar import critical_k, failure_bound, rational_bounds, reversal_values
from crux_pipeline.model import Claim, Convention, Factor, FactorKey, System

CV100 = Convention(100, "mass", "zeroZero")
CV20 = Convention(20, "mass", "zeroZero")
KN = FactorKey("example:fert-N", "0", "FR")
KD = FactorKey("example:diesel", "0", "FR")
KE = FactorKey("example:elec", "0", "FR")

FACTORS = {
    KN: Factor(F(55, 10), F(12, 10)),
    KD: Factor(F(27, 10), F(105, 100)),
    KE: Factor(F(45, 100), F(11, 10)),
}


def make_claim(cv_b=CV100, fu_b="1 kg"):
    a = System("1 kg", CV100, {KN: F(4, 1000), KD: F(12, 1000), KE: F(5, 100)})
    b = System(fu_b, cv_b, {KN: F(8, 1000), KD: F(10, 1000), KE: F(5, 100)}, {"pesticide": F(1, 1000)})
    return Claim(a, b)


def test_holds_at_k2_and_reports_dependencies():
    claim = make_claim()
    r = check(claim, rational_bounds(FACTORS, 2.0, outward=True))
    assert r.holds
    assert r.cancelled == [KE]  # 灌水電力は同量なので相殺
    assert set(r.used_bounds) == {(KN, "lb"), (KD, "ub")}  # 片側だけ使う
    assert r.hole_assumptions == ["pesticide"]  # 下限 0 の仮定に依存


def test_threatening_hole_blocks_proof():
    claim = make_claim()
    claim.a.holes["pesticide"] = F(2, 1000)  # A の方が穴を多く使う
    r = check(claim, rational_bounds(FACTORS, 0.0, outward=True))
    assert not r.holds and r.threatening_holes == ["pesticide"]


def test_mismatched_convention_or_fu_is_rejected():
    with pytest.raises(ValueError):
        make_claim(cv_b=CV20)
    with pytest.raises(ValueError):
        make_claim(fu_b="1 kg 出荷規格")


def test_kstar_matches_closed_form():
    # Δ上界(k) = -0.004·5.5/1.2^k + 0.002·2.7·1.05^k = 0 を解いた値
    expected = math.log(0.022 / 0.0054) / math.log(1.2 * 1.05)
    ks = critical_k(make_claim(), FACTORS)
    assert ks.k_hi is not None
    assert ks.k_lo <= expected <= ks.k_hi + 1e-3


def test_rounding_is_sound():
    ks = critical_k(make_claim(), FACTORS)
    assert check(make_claim(), rational_bounds(FACTORS, ks.k_lo, outward=True)).holds
    assert not check(make_claim(), rational_bounds(FACTORS, ks.k_hi, outward=False)).holds


def test_reversal_value_for_nitrogen():
    rv = reversal_values(make_claim(), FACTORS)
    # 軽油を点推定に固定：-0.004·q + 0.002·2.7 = 0 → q = 1.35
    assert rv[KN] == F(135, 100)
    assert KE not in rv


def test_failure_bound():
    assert failure_bound(12, 2.0) == pytest.approx(12 * 0.02275, rel=1e-3)


def test_z3_agrees_with_baseline():
    z3 = pytest.importorskip("z3")
    from crux_pipeline.z3_check import check_z3

    claim = make_claim()
    holds, core = check_z3(claim, rational_bounds(FACTORS, 2.0, outward=True))
    assert holds
    assert "lb:example:fert-N" in core and "ub:example:diesel" in core


def test_negative_factor_bounds_are_ordered():
    k = FactorKey("example:soil-stock", "0", "FR")
    b = rational_bounds({k: Factor(F(-2), F(12, 10))}, 2.0, outward=True)
    lo, hi = b[k]
    assert lo < hi < 0
    assert lo <= F(-288, 100) and hi >= F(-2, 1) / F(144, 100)


def test_hole_budget_threshold():
    from crux_pipeline.baseline import hole_budget

    claim = make_claim()
    claim.a.holes["pesticide"] = F(3, 1000)  # A が 0.002 多く使う → 脅かす穴
    b = rational_bounds(FACTORS, 0.0, outward=True)
    hb = hole_budget(claim, b)
    # 余裕 = 0.004·5.5 − 0.002·2.7 = 0.0166、反転値 = 0.0166 / 0.002 = 8.3
    assert hb.delta == {"pesticide": F(2, 1000)}
    assert abs(float(hb.margin) - 0.0166) < 1e-6
    assert abs(float(hb.threshold["pesticide"]) - 8.3) < 1e-3

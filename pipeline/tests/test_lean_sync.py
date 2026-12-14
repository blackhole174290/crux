"""Lean の Crux/Proofs/Example.lean に書いた区間と、Python の結論が一致することを確かめる。

Lean 側の数値を変えたら、ここも同じ値に直す（符号一致の回帰テスト）。
"""

from fractions import Fraction as F

from crux_pipeline.baseline import check
from crux_pipeline.kstar import critical_k, rational_bounds
from tests.test_baseline import FACTORS, KD, KE, KN, make_claim

K_LO = 6.0772705078125
K_HI = 6.077880859375

# Lean の holds_klo の仮定（外向き丸め）
LEAN_KLO = {
    KN: (F(1816171423, 1000000000), F(2081989591, 125000000)),
    KD: (F(1003600031, 500000000), F(3631924957, 1000000000)),
    KE: (F(252149417, 1000000000), F(803095253, 1000000000)),
}

# Lean の InBoxHi（内向き丸め）
LEAN_KHI = {
    KN: (F(453992333, 250000000), F(260277661, 15625000)),
    KD: (F(2007140291, 1000000000), F(3632033113, 1000000000)),
    KE: (F(1008539, 4000000), F(803141971, 1000000000)),
}


def test_kstar_bracket_matches_lean():
    ks = critical_k(make_claim(), FACTORS)
    assert (ks.k_lo, ks.k_hi) == (K_LO, K_HI)


def test_lean_bounds_match_python():
    assert rational_bounds(FACTORS, K_LO, outward=True) == LEAN_KLO
    assert rational_bounds(FACTORS, K_HI, outward=False) == LEAN_KHI


def test_same_conclusions_as_lean():
    assert check(make_claim(), LEAN_KLO).holds  # holds_klo
    assert not check(make_claim(), LEAN_KHI).holds  # fails_khi


def test_used_bounds_match_lean_deps():
    # Lean の #deps holds_klo：使用した仮定 [h_n_lb, h_d_ub, h_pest_lb]
    r = check(make_claim(), LEAN_KLO)
    assert set(r.used_bounds) == {(KN, "lb"), (KD, "ub")}
    assert r.hole_assumptions == ["pesticide"]
    assert r.cancelled == [KE]  # 灌水電力の境界はどちらも使わない

import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Crux.Core.Example
import Crux.Core.Deps

/-!
# Crux.Proofs.Example

`Crux.Core.Example` のクレーム（数値はすべて説明用の仮値）について、
Critical k* を成立定理と反例定理の2本で挟む（設計書 原則5）。

区間の値は `pipeline/` の `rational_bounds` が出したもの。
Python 側の `tests/test_lean_sync.py` が同じ値で同じ結論になることを確かめている。

* k_lo = 6.0772705078125：外向きに丸めた区間で、クレームは成立する
* k_hi = 6.077880859375 ：内向きに丸めた区間の中に、反例がある
-/

-- 仮定をわざと使わない例があるので、未使用変数の警告は止める
set_option linter.unusedVariables false

namespace Crux.Proofs.Example

open Crux Crux.Example

/-! ## linarith の挙動確認 -/

/-- 上限だけで足りる不等式に下限 `h_lb` も渡しても、`linarith` は `h_lb` を参照しない
    （Lean 4.36.0 / Mathlib v4.36.0 で確認）。 -/
theorem linPlain (q : Rat) (h_lb : 26/10 ≤ q) (h_ub : q ≤ 28/10) : q * 2 ≤ 56/10 := by
  linarith

/--
info: Crux.Proofs.Example.linPlain
  使用した仮定: [h_ub]
  使用しなかった仮定: [h_lb]
-/
#guard_msgs in
#deps linPlain

/-! ## 成立定理（k_lo、外向き丸め） -/

/-- 灌水電力（kElec）は A と B が同量使うので相殺され、その境界は要らないはず。 -/
theorem holds_klo (p : Params)
    (h_n_lb    : (1816171423 : Rat) / 1000000000 ≤ p.q kN)
    (h_n_ub    : p.q kN ≤ (2081989591 : Rat) / 125000000)
    (h_d_lb    : (1003600031 : Rat) / 500000000 ≤ p.q kDiesel)
    (h_d_ub    : p.q kDiesel ≤ (3631924957 : Rat) / 1000000000)
    (h_e_lb    : (252149417 : Rat) / 1000000000 ≤ p.q kElec)
    (h_e_ub    : p.q kElec ≤ (803095253 : Rat) / 1000000000)
    (h_pest_lb : 0 ≤ p.hole "pesticide") :
    claim.Holds p := by
  simp only [Claim.Holds, Emits, claim, sysA, sysB, List.map_cons, List.map_nil,
    List.sum_cons, List.sum_nil]
  linarith

/--
info: Crux.Proofs.Example.holds_klo
  使用した仮定: [h_n_lb, h_d_ub, h_pest_lb]
  使用しなかった仮定: [h_n_ub, h_d_lb, h_e_lb, h_e_ub]
-/
#guard_msgs in
#deps holds_klo

/-- 同じ定理を `crux_min` で証明し、極小な仮定だけを残す。 -/
theorem holds_klo_min (p : Params)
    (h_n_lb    : (1816171423 : Rat) / 1000000000 ≤ p.q kN)
    (h_n_ub    : p.q kN ≤ (2081989591 : Rat) / 125000000)
    (h_d_lb    : (1003600031 : Rat) / 500000000 ≤ p.q kDiesel)
    (h_d_ub    : p.q kDiesel ≤ (3631924957 : Rat) / 1000000000)
    (h_e_lb    : (252149417 : Rat) / 1000000000 ≤ p.q kElec)
    (h_e_ub    : p.q kElec ≤ (803095253 : Rat) / 1000000000)
    (h_pest_lb : 0 ≤ p.hole "pesticide") :
    claim.Holds p := by
  simp only [Claim.Holds, Emits, claim, sysA, sysB, List.map_cons, List.map_nil,
    List.sum_cons, List.sum_nil]
  crux_min linarith

/--
info: Crux.Proofs.Example.holds_klo_min
  使用した仮定: [h_n_lb, h_d_ub, h_pest_lb]
  使用しなかった仮定: [h_n_ub, h_d_lb, h_e_lb, h_e_ub]
-/
#guard_msgs in
#deps holds_klo_min

/-! ## 反例定理（k_hi、内向き丸め） -/

/-- k_hi の区間（内向きに丸めたので、真の区間の内側にある）。 -/
def InBoxHi (p : Params) : Prop :=
  (453992333 : Rat) / 250000000 ≤ p.q kN ∧ p.q kN ≤ (260277661 : Rat) / 15625000 ∧
  (2007140291 : Rat) / 1000000000 ≤ p.q kDiesel ∧
    p.q kDiesel ≤ (3632033113 : Rat) / 1000000000 ∧
  (1008539 : Rat) / 4000000 ≤ p.q kElec ∧ p.q kElec ≤ (803141971 : Rat) / 1000000000 ∧
  0 ≤ p.hole "pesticide"

/-- 反例：窒素の係数を下限、軽油の係数を上限、穴を 0 に置いた点。 -/
def witness : Params where
  q k :=
    if k = kN then (453992333 : Rat) / 250000000
    else if k = kDiesel then (3632033113 : Rat) / 1000000000
    else (1008539 : Rat) / 4000000
  hole _ := 0

theorem fails_khi : ∃ p : Params, InBoxHi p ∧ ¬ claim.Holds p := by
  refine ⟨witness, ?_, ?_⟩
  · simp [InBoxHi, witness, kN, kDiesel, kElec]
    norm_num
  · simp [Claim.Holds, Emits, claim, sysA, sysB, witness, kN, kDiesel, kElec]
    norm_num

end Crux.Proofs.Example

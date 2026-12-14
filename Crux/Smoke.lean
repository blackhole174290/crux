import Mathlib.Tactic.Linarith

/-!
# Phase 0 の動作確認

Mathlib の `linarith` が `Rat` 上の不等式を解けることだけを確かめる。
CI でこのファイルが通れば、Phase 0 の完了条件（Mathlib を import した
パッケージが `lake build` に通る）を満たす。
-/

namespace Crux.Smoke

/-- 係数に上限だけが与えられたとき、線形の不等式が導けること。 -/
example (q : Rat) (h_ub : q ≤ 7) : 3 * q < 22 := by
  linarith

/-- 上限と下限を別々の仮定として受け取る形（設計書 原則5）。
    証明に必要なのは片側だけなので、`h_lb` は使われない。
    Phase 1 で、証明項が `h_lb` を参照するかどうかを `Deps` で確かめる。 -/
example (q d : Rat) (h_lb : 26/10 ≤ q) (h_ub : q ≤ 28/10) (h_d : d = 2) :
    q * d ≤ 56/10 := by
  subst h_d
  linarith

end Crux.Smoke

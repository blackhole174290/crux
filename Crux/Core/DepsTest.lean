import Crux.Core.Deps

/-!
# Crux.Core.DepsTest

`#deps` と `crux_min` の動作確認（Mathlib なし、コアの `omega` で確かめる）。
期待する出力を `#guard_msgs` で固定し、変わったらビルドが落ちるようにする。
-/

-- 例では仮定をわざと使わないので、未使用変数の警告は止める
set_option linter.unusedVariables false

namespace Crux.DepsTest

/-- 項で直接証明：`h2` は参照されない。 -/
theorem direct (a b : Nat) (h1 : a ≤ 3) (h2 : b ≤ 5) : a ≤ 3 := h1

/--
info: Crux.DepsTest.direct
  使用した仮定: [h1]
  使用しなかった仮定: [h2]
-/
#guard_msgs in
#deps direct

/-- `omega` は不要な `h2` を参照しない（Lean 4.36.0 で確認）。 -/
theorem viaOmega (a b : Nat) (h1 : a ≤ 3) (h2 : b ≤ 5) : a + 1 ≤ 4 := by
  omega

/--
info: Crux.DepsTest.viaOmega
  使用した仮定: [h1]
  使用しなかった仮定: [h2]
-/
#guard_msgs in
#deps viaOmega

/-- `crux_min` で不要な仮定を外してから `omega` で閉じる。 -/
theorem viaMin (a b : Nat) (h1 : a ≤ 3) (h2 : b ≤ 5) : a + 1 ≤ 4 := by
  crux_min omega

/--
info: Crux.DepsTest.viaMin
  使用した仮定: [h1]
  使用しなかった仮定: [h2]
-/
#guard_msgs in
#deps viaMin

end Crux.DepsTest

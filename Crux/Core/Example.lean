import Crux.Core.Types

/-!
# Crux.Core.Example

型の使い方を示す最小の例。数値は説明用の仮値で、実データではない。
Phase 1 では、この形のデータを Python が自動生成する。
-/

namespace Crux.Example

def cv100 : Convention := ⟨100, .mass, .zeroZero⟩
def cv20  : Convention := ⟨20,  .mass, .zeroZero⟩

def kN      : FactorKey := ⟨"example:fert-N", "0", "FR"⟩
def kDiesel : FactorKey := ⟨"example:diesel", "0", "FR"⟩
def kElec   : FactorKey := ⟨"example:elec",   "0", "FR"⟩

/-- A：窒素は少なく、軽油は多い。灌水電力は B と同量（相殺される）。 -/
def sysA : System "1 kg" cv100 :=
  { uses  := [(kN, 4/1000), (kDiesel, 12/1000), (kElec, 5/100)]
    holes := [] }

/-- B：窒素は多く、軽油は少ない。農薬の製造は背景データと未接続（穴）。 -/
def sysB : System "1 kg" cv100 :=
  { uses  := [(kN, 8/1000), (kDiesel, 10/1000), (kElec, 5/100)]
    holes := [("pesticide", 1/1000)] }

/-- GWP の時間地平だけが違う B。 -/
def sysB20 : System "1 kg" cv20 :=
  { uses := sysB.uses, holes := sysB.holes }

def claim : Claim "1 kg" cv100 := ⟨sysA, sysB⟩

/- 計上規約の違う系同士は `Claim` にできない（型エラーになることを確認する）。 -/
#check_failure (⟨sysA, sysB20⟩ : Claim "1 kg" cv100)

/- 機能単位の違う系同士も同様。 -/
#check_failure (⟨sysA, sysB⟩ : Claim "1 kg 出荷規格" cv100)

end Crux.Example

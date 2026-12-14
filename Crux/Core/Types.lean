/-!
# Crux.Core.Types

比較クレームの型の骨格（設計書 §5）。Mathlib に依存せず、コアの `Rat` だけで書く。

設計上の決まり：
* 排出量は関数形 `Emits` の1本だけで定義する。axiom は生成しない。
* 係数の境界は、定理の局所仮定として上限・下限を別々に受け取る。
* 機能単位 `fu` と計上規約 `cv` は型の添字にし、違う系同士は `Claim` にできない。
-/

namespace Crux

/-- 区間の被覆仕様。区間が何を意味するか自体が仮定になる。 -/
inductive Coverage where
  /-- 定義上・物理的な確定境界 -/
  | hard
  /-- 幾何平均 ÷ GSD^k 〜 × GSD^k で切り出した対数正規分布の区間 -/
  | lognormal (k : Rat) (gsd : Rat)
  /-- 専門家判断による区間 -/
  | expert (reason : String)
  deriving Repr

/-- 証拠の信頼区分。pedigree は5指標（信頼性・完全性・時間・地理・技術）の品質スコア。 -/
inductive EvidenceLevel where
  | measured (sourceId : String) (pedigree : Fin 5 → Fin 5)
  | database (sourceId : String) (version : String)
  | proxy    (sourceId : String) (reason : String)
  | assumed  (reason : String)

/-- 配分規則。選択そのものが明示仮定。 -/
inductive AllocationRule where
  | economic | mass | energy | systemExpansion
  deriving Repr, DecidableEq

/-- 生物起源炭素の計上規約。 -/
inductive BiogenicRule where
  | zeroZero | minusOnePlusOne
  deriving Repr, DecidableEq

/-- 計上規約。違えば別の型になり、比較できない。 -/
structure Convention where
  gwpHorizon : Nat
  allocation : AllocationRule
  biogenic   : BiogenicRule
  deriving Repr, DecidableEq

/-- 係数の同一性。A と B の共有判定はこのキーの一致で行う。 -/
structure FactorKey where
  sourceId  : String
  version   : String
  geography : String
  deriving Repr, DecidableEq

/-- 機能単位と計上規約で添字付けた製品系。 -/
structure System (fu : String) (cv : Convention) where
  /-- 係数キーと、機能単位あたりの活動量（v0.1 は確定値） -/
  uses  : List (FactorKey × Rat)
  /-- 背景データと未接続の入力（穴）と、その活動量 -/
  holes : List (String × Rat)

/-- 不確実な値の組。排出量の唯一の入力。 -/
structure Params where
  /-- 係数の値 -/
  q    : FactorKey → Rat
  /-- 穴の係数の値 -/
  hole : String → Rat

/-- 排出量。関数形1本で定義し、成立定理と反例定理の両方がこれを参照する。 -/
def Emits {fu : String} {cv : Convention} (s : System fu cv) (p : Params) : Rat :=
  (s.uses.map fun (k, x) => p.q k * x).sum +
  (s.holes.map fun (h, x) => p.hole h * x).sum

/-- 比較クレーム。`a` と `b` は同じ機能単位・計上規約でなければ型が合わない。 -/
structure Claim (fu : String) (cv : Convention) where
  a : System fu cv
  b : System fu cv

/-- クレーム「A の排出は B より少ない」が、値の組 `p` の下で成り立つこと。 -/
def Claim.Holds {fu : String} {cv : Convention} (c : Claim fu cv) (p : Params) : Prop :=
  Emits c.a p < Emits c.b p

end Crux

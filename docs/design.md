# 基本設計書 v2.1：LCA比較クレームの形式検証フレームワーク Crux

Dec 14, 2026 · @Babain

## 0. 改訂の要点

v2 はレビューの設計上の4指摘をすべて採り入れ、うち3点は指摘より一般化した形でカーネルに組み込んだ。需要評価は事実確認の結果、一部を修正した。

| 論点 | 判定 | v2 での設計変更 |
| --- | --- | --- |
| Lean 4 の必然性 | 採用・強化 | 証拠の境界を `axiom` として生成し、`#print axioms` で証明が使った証拠を直接取り出す。Phase 1 末に Python ベースラインとの比較ゲートを置く（§1・§8） |
| 完全一致相殺の限界 | 採用・一般化 | 共有の単位をプロセスから係数（出典ID・版・地理）に変える。差分を係数ごとにくくり出し、完全一致は活動量差ゼロの特例とする（原則3） |
| 負の排出で非対称性が破綻 | 採用・一般化 | 穴を下限つき片側区間で表す。下限0は既定の明示仮定とし、A側・B側ではなく活動量差の符号で脅威を判定する（原則4） |
| pedigree→区間で仮定が隠れる | 採用・拡張 | 被覆仕様を型に持たせ、証明が使った区間の非被覆確率の和を「結論の非成立確率の上界」として出力する。反転境界を主出力に上げる（原則5） |
| 需要：グリーンクレーム法務 | 修正 | EU Green Claims Directive は2026年11月4日に撤回方針が示された。根拠を EmpCo 指令と UCPD に置き換え、評価を下げる（§9） |
| 第2ドメインを武器にする | 不採用 | 対象ドメインは Agribalyse 3.2 Core の農産物に絞り、施設園芸は設計書の対象から外す（§6） |

レビュー外で加えた変更：

- Mathlib を v0.1 から導入する。記号変数を含む不等式に `linarith` が要るため。
- 生物起源炭素の計上規約を、比較クレームの明示仮定に加える。
- 先行研究に区間LCA・比較LCAの判別分析・アフィン演算を加え、新規性の主張を絞り直す。
- 「証明不能」を「区間内に反例があることの証明」に置き換える。

### v2.1 の変更（再レビュー反映）

| 指摘 | 判定 | 設計変更 |
| --- | --- | --- |
| 反転境界の定義が被覆水準に依存している | 採用 | 主出力を Critical k\*（全係数を GSD^k で同時に広げて初めて反例が出る k）にする。各係数の反転値は、他を点推定に固定して出す（原則5） |
| 下限・上限を1つの公理にまとめている | 採用 | 上限・下限を別の仮定にし、非成立確率の上界を片側 α/2 の和にする（原則5） |
| 定数形と関数形の二重表現・axiom の大量生成 | 採用 | 関数形1本に統一し、境界は定理の局所仮定として受け取る。axiom は生成しない（§5） |
| 型添字が定理と断絶している | 採用 | 定理を `Claim.Holds` 経由で書き、規約の不一致をコンパイルエラーにする（§5） |
| 機能単位を面積あたりにしない | 採用（理由は修正） | 製品比較のクレームなので出荷量あたりに固定する。収量差は明示仮定か区間パラメータで扱う（§6） |
| 上界は条件付き確率で書く | 採用 | モデル・活動量・穴の仮定を条件部に分ける（原則5） |
| v0.2 の多段グラフの扱いが曖昧 | 採用 | openLCA / Brightway の計算結果を受け取り、スケーリング量は確定値として明示仮定にする（§6） |
| Phase 1 が過積載 | 採用 | Phase 1 前の要調査は `linarith` の挙動確認だけにする。技術ゲートは Python＋Z3 実装との並列比較にする（§7・§8） |

この変更で、使用仮定の取り出しは Lean 標準の `#print axioms` ではなく自前のメタ関数になる。そのため Lean を選ぶ理由を §1 で絞り直した。

## 1. 目的と位置づけ

比較LCAの結論「A は B より排出が少ない」が、どの証拠とどの前提に依存して成り立つかを、第三者が小さなカーネルだけで再検証できる形で出力する。

### 背景と課題

LCAでは全段階で不確実性が生じるが、その伝播と報告はISO適合の必須要件ではなく、実務では省略されがちである。結果は点推定で示され、配分方法・システム境界・GWP時間地平・カットオフ基準・生物起源炭素の扱いは本文に埋もれる。どの前提が崩れると結論が反転するかは、読み手が再計算しない限り分からない。

### 目的

排出係数と活動量を「出典ID・データ品質・被覆仕様つきの証拠」として分離管理する。その上の比較クレームを Lean 4 で機械検証し、依存する証拠・仮定・Critical k\*（結論が覆るまでの余裕）を出力するOSS基盤を作る。

### 位置づけ

第三者検証や認証の代替ではない。openLCA / Brightway の置き換えでもなく、その計算結果を証拠として受け取る研究用の検証エンジンである。

### Lean 4 を選ぶ理由

v0.1 の計算そのもの（共有項の消去、有理数の線形和の上下限）は Python や Z3 でも書ける。Lean を選ぶ理由は計算ではなく、次の3つの成果物にある。

| 価値 | Lean での実現 | Python / Z3 との差 |
| --- | --- | --- |
| 再検証できる証明オブジェクト | 定理と証明を配布し、受け手は `lake build` だけで再検証する | 計算結果の再現には計算エンジン全体を信用する必要がある |
| 構造的不変条件 | 機能単位と計上規約を型の添字にし、規約の違う2系統の比較をコンパイル不能にする | 実行時チェックに留まる |
| 使用仮定の抽出 | 境界を定理の局所仮定にし、証明項が参照した仮定を数行のメタ関数で列挙する | Z3 の unsat core でも近い一覧は取れる。差は小さなカーネルで再検証できるかだけ |

Lean 固有の価値は上の2つで、3つ目は Z3 でも近いことができる。

### 信頼の範囲

Lean の証明が保証するのは「定理の仮定がすべて成り立てば不等式が成り立つ」ことまでである。仮定に入る数値が元データを正しく写しているか、openLCA / Brightway のスケーリング計算が正しいかは Lean の外にある。各数値に元データのハッシュと取得版を付け、第三者が生成を再実行して突き合わせられるようにする。

### 必然性の検証

Phase 1 末に、同じ比較を Python（`fractions`）＋Z3 で書いた実装と並べる。Lean でなければ得られない出力か検証保証を具体的に1行も示せなければ、Lean をやめて Python＋Z3 に切り替える。その場合も、原則3〜5（係数単位の相殺・片側区間の穴・Critical k\*）は手法としてそのまま残る。本PJの成果の中心は手法で、Lean はその実装の一つである。

## 2. 先行研究との差分

区間・相殺・判別基準の個々の部品にはすべて先行がある。空いているのは「区間つき比較の機械証明」と「証明から依存証拠を取り出すこと」の組み合わせだけで、本PJはそこに置く。

| 領域 | 既存の到達点 | 本PJの立ち位置 |
| --- | --- | --- |
| 保証ケース（機能安全） | [Isabelle/SACM](https://arxiv.org/pdf/2009.12154) が証明支援系で保証ケースの整合性と追跡可能性を担保 | 参入しない。「仮定を明示引数にする」設計思想のみ借用 |
| 証拠分類の体系 | [DIDEO](https://ebooks.iospress.nl/pdf/doi/10.3233/978-1-61499-830-3-960) が証拠型を44個定義（薬物相互作用領域） | 分類を自作しない。pedigree 行列と出典の版を型に載せる |
| LCA不確実性（確率） | モンテカルロが標準。比較LCAで独立サンプリングを使うべきでないことは[決着済み](https://link.springer.com/article/10.1007/s11367-018-1444-x) | 確率分布は実装しない |
| LCA不確実性（区間） | 区間演算・ファジー区間演算は不確実性手法の一つとして[既に整理されている](https://link.springer.com/article/10.1007/s11367-019-01663-1) | 区間演算そのものの新規性は主張しない |
| 比較LCAの数理 | [比較分析・判別分析の定式化](https://scholarlypublications.universiteitleiden.nl/access/item%3A2728785/view)、[比較LCAの原理と記法](https://link.springer.com/article/10.1007/s11367-020-01851-4)、[不確実性下で何が結論できるか](https://agris.fao.org/search/fr/records/65df95807c7033e84bee3f9e) | 記法と判別基準を借用する |
| 相関を保つ区間計算 | アフィン演算が共有の雑音記号で相関を保ち、幅の爆発を抑える | 記号的相殺の数理は既知として借用。出典IDを雑音記号に使う点だけが固有 |
| LCA計算エンジン | openLCA / Brightway が行列計算とMCを実装 | 置き換えない。結果を証拠として受け取る |
| 比較クレームの機械証明 | 今回の検索範囲では該当する実装は見つからなかった | **ここに置く** |

### なぜこの一点が空いているか

比較LCAの不確実性は数値計算の問題として扱われ、従属サンプリングで数値側の課題はほぼ片付いた。数値計算は「この条件下で A が小さい」を出すが、「どの証拠と前提に依存してそう言えるか」は出さない。依存関係の列挙は証明器の得意分野で、LCAに持ち込んだ例は見当たらない。

### 需要フィルタ（採択条件）

同じ型システムを生化学ドメイン（CYP代謝系の薬物相互作用）に適用する構想は、臨床判断をスコープ外に置いた時点で仮定監査を要求する主体が消えるため見送った。本PJはドメイン選定に需要条件を課す。すなわち、**前提の明示が制度的または学術的に要求され、現在それを人間が手作業でやっている領域に限る**。

## 3. ゴールと非ゴール

到達点は「開放データだけで、比較クレームの成否・依存する証拠と仮定・Critical k\*・非成立確率の上界を機械出力できること」に置く。絶対値のフットプリント算定は最後まで目指さない。

### 段階的ゴール

| バージョン | マイルストーン | 達成状態 |
| --- | --- | --- |
| v0.1 | 最小カーネル実証 | Agribalyse 3.2 Core の農産物1品目（同一品目・栽培方式違いの2系統）を手打ちデータで定義する。係数単位の相殺・片側区間の穴・被覆仕様を Lean 4 で実装し、成立定理と反例定理で Critical k\* を挟んで、使用仮定の一覧を出す |
| v0.2 | データ自動連携 | Agribalyse 3.2 Core を openLCA / Brightway で計算した結果から、出典ハッシュと pedigree 由来区間を含む .lean を Python で自動生成する |
| v0.3 | 自動検証・仮定監査 | 自動証明タクティクで、使用仮定の最小化・Critical k\*・各係数の反転値・非成立確率の上界を一覧出力する |
| v1.0 | 穴つき検証基盤 | 穴の下限・上限を含めて「下界＋穴の一覧」を出力し、データ更新で既存定理が壊れることを CI で検出する |

### 非ゴール

- **絶対値フットプリントの算定**：扱うのは差分の符号と下界のみ。
- **確率的な主張**：「95%で A < B」とは言わない。出すのは被覆仮定つきの決定論的定理と、その非成立確率の上界だけ。
- **確率分布とモンテカルロの実装**：分布推定は外部ツールの仕事とする。
- **LCA計算エンジンの自作**：行列計算とインベントリ管理は openLCA / Brightway に任せる。
- **クローズドDBへの依存**：ecoinvent 等には依存せず、合法的に再配布・自動取得できるデータのみを使う。
- **認証・第三者検証の代替**：EPD審査、CBAM申告書の生成、排出量取引向け算定はスコープ外。

## 4. 全体アーキテクチャ

連続・確率的な量の処理と、離散・厳密な論理検証を混ぜないため、システムを3層に分ける。pedigree から区間への変換までを Python 側で終え、Lean には有理数と公理しか渡さない。

&#91;embedded content: 3層分離アーキテクチャ · 生成・証明・監査とベースライン\]

第1層の生成物は手編集しない。データが更新されれば第2層の型チェックが落ち、CI と 比較実装との符号一致検査がそれを検出する。

## 5. コア論理・型システムの設計方針

設計の中核は「差分を係数ごとにくくり出し、共有された不確実性を区間に入れる前に消す」ことにある。以下5原則をカーネルの核とする。

### 原則 1：数値に Float を使わず有理数を使う

Lean 4 の Float はカーネル内で不等式を証明できない。係数と活動量は有理数で表し、誤差は区間の上下限として保持する。

### 原則 2：証拠区分・データ品質・被覆仕様を型で分ける

すべての係数に由来タグを付け、証明の信頼度を型レベルで追跡する。分類体系は自作せず、pedigree 行列（信頼性・完全性・時間的・地理的・技術的代表性の5指標）をそのまま載せる。加えて、その区間が何を意味するか（確定境界か、分布の切り出しか）を被覆仕様として持たせる。

### 原則 3：係数単位の記号的相殺

共有の単位はプロセスではなく係数とする。同じ係数（出典ID・版・地理が一致）を A と B が使うなら、差分ではその係数をくくり出せる。

```latex
\Delta = E_A - E_B = \sum_{p \in S} q_p \,(x_{A,p} - x_{B,p}) \;+\; \sum_{i \notin S} q_i\, x_{A,i} \;-\; \sum_{j \notin S} q_j\, x_{B,j}
```

共有項の区間幅は |x\_A − x\_B| × (係数の幅) になり、区間を先に足す場合の (x\_A + x\_B) × (係数の幅) より狭い。活動量が A=100、B=120 なら幅は 220 から 20 へ、11分の1になる。完全一致（x\_A = x\_B）は幅ゼロの特例である。

- **地理や版が違う係数**は別の係数として扱う。相関はあり得るが、v0.1 では使わない。
- **活動量も区間の場合**、q × Δx は双線形になる。4頂点の積で囲う補題を Bounds.lean に置く。
- **数理の出自**：これはアフィン演算の「共有雑音記号は相殺される」と同じ発想である。固有なのは、雑音記号に LCA の出典IDを使い、何が消えたかを証明に残す点だけである。
- **監査証跡**：相殺された係数の境界は証明に使われないため、使用仮定の一覧から消える。

### 原則 4：開放データの穴は下限つき片側区間

未接続の入力 h は係数が未知で、\[L\_h, +∞) とだけ分かっているものとして扱う。L\_h = 0 は既定値だが、それ自体が依存一覧に載る明示仮定である。穴の脅威は A側・B側ではなく、活動量差 Δx\_h = x\_{A,h} − x\_{B,h} の符号で決まる。

| 活動量差 Δx\_h | 結論 A < B への影響 | 必要なもの |
| --- | --- | --- |
| = 0（両系統が同量使う） | 相殺され影響しない | なし |
| < 0（A の方が少ない） | 寄与は L\_h × Δx\_h 以下で、上から押さえられる | 下限 L\_h の仮定 |
| > 0（A の方が多い） | 上から押さえられない | 係数の上限（proxy 証拠）。無ければ「係数が t\_h 未満なら成立」という条件つき定理を出す |

v1 の非対称性（A側の穴だけが脅かす）は、A にだけある穴（Δx > 0）と B にだけある穴（Δx < 0、L = 0）の特例として含まれる。生物由来の投入物、リサイクル材、systemExpansion の控除を含む入力では、生成器は L\_h = 0 を既定にせず、警告を出して明示指定を求める。

### 原則 5：主出力は Critical k\*、確率は条件付きで出す

pedigree 由来の区間は対数正規分布の切り出しで、確定境界ではない。係数 i の区間を幾何平均 m\_i と GSD\_i で \[m\_i ÷ GSD\_i^k, m\_i × GSD\_i^k\] と書くと、k = 2 で各区間の非被覆確率は約5%（片側約2.3%）になる。

**主出力：Critical k\***。全係数の区間を同じ k で同時に広げたとき、初めて反例（E\_A ≥ E\_B）が現れる k を k\* とする。k\* = 2.4 なら「全係数を対数空間で 2.4σ まで同時に不利側へ振っても結論は覆らない」という意味になる。k\* は各係数の GSD には依存するが、被覆水準の選び方には依存しない。

- Python が二分探索で k\_lo < k\* ≤ k\_hi を求め、Lean は「k\_lo の区間で成立」と「k\_hi の区間に反例がある」の2定理で挟む。
- GSD^k は一般に無理数なので、成立定理の区間は外向きに、反例定理の区間は内向きに有理数へ丸める。こうすれば丸めで結論が甘くならない。
- 穴の係数は GSD を持たないため k の対象外で、下限の仮定（原則4）として別に扱う。

**副出力：各係数の反転値**。他の係数を点推定（幾何平均）に固定したとき、その係数がいくらで結論が反転するかを示す。指定した k の下で他を不利側に置いた場合の値とは分けて出力する。

**非成立確率の上界**。線形の比較では、各係数について使われるのは片側の境界だけである（活動量差が正なら上限、負なら下限）。上下限を別の仮定にすれば、和に足すのは片側の非被覆確率 α\_i/2 で済む。この上界は、確率で評価できない仮定を条件部に置いた条件付き確率として書く。

```latex
P\left(E_A \ge E_B \;\middle|\; \mathcal{H}_{\text{model}},\, \mathcal{H}_{\text{act}},\, \mathcal{H}_{\text{holes}}\right) \;\le\; \sum_{i \in U} \frac{\alpha_i}{2}
```

- H\_model：各係数が対数正規分布に従い、pedigree から GSD への変換が正しい
- H\_act：活動量に誤差がない（v0.1 は確定値、v0.2 はスケーリング量を確定値とする）
- H\_holes：穴の係数が下限 L\_h 以上である
- U：証明が使った片側境界の集合。相殺で U が減るほど上界は締まる
- 独立性の仮定は要らない（和集合上界）。k = 2 で境界を12個使えば上界は約28%になり、これも隠さず出力する。

### 型定義の骨格（v0.1 想定）

```lean
/-- 区間の被覆仕様。区間の意味そのものが仮定 -/
inductive Coverage
  | hard                                       -- 定義上・物理的な確定境界
  | lognormal (k : Rat) (gsd : Rat)            -- GSD^k で切り出し
  | expert (reason : String)

inductive EvidenceLevel
  | measured (sourceId : String) (pedigree : Fin 5 → Fin 5)
  | database (sourceId : String) (version : String)
  | proxy    (sourceId : String) (reason : String)
  | assumed  (reason : String)

inductive AllocationRule | economic | mass | energy | systemExpansion
inductive BiogenicRule   | zeroZero | minusOnePlusOne

/-- 計上規約。違えば別の型になり比較できない -/
structure Convention where
  gwpHorizon : Nat
  allocation : AllocationRule
  biogenic   : BiogenicRule

/-- 係数の同一性。共有判定はこのキーの一致で行う -/
structure FactorKey where
  sourceId  : String
  version   : String
  geography : String

/-- 機能単位と規約で添字付けた製品系 -/
structure System (fu : String) (cv : Convention) where
  uses  : List (FactorKey × Rat)   -- 係数キーと活動量（v0.1 は確定値）
  holes : List (String × Rat)      -- 未接続入力と活動量

/-- 不確実な値の組。排出量の唯一の入力 -/
structure Params where
  q    : FactorKey → Rat           -- 係数の値
  hole : String → Rat              -- 穴の係数の値

/-- 排出量は関数形1本で定義する -/
def Emits {fu : String} {cv : Convention} (s : System fu cv) (p : Params) : Rat :=
  (s.uses.map fun (k, x) => p.q k * x).sum + (s.holes.map fun (h, x) => p.hole h * x).sum

/-- a と b は同じ fu・cv でなければ型が合わない -/
structure Claim (fu : String) (cv : Convention) where
  a : System fu cv
  b : System fu cv

def Claim.Holds {fu : String} {cv : Convention} (c : Claim fu cv) (p : Params) : Prop :=
  Emits c.a p < Emits c.b p
```

### 定理の形

境界は axiom にせず、定理の局所仮定として受け取る。公理系は汚れず、成立定理と反例定理は同じ `Emits` を参照する。上限と下限は別の仮定にする。

```lean
-- Data/CropCompare.lean（自動生成・手編集禁止。数値は説明用の仮値）
def kN      : FactorKey := ⟨"agb:fert-N", "3.2", "FR"⟩
def kDiesel : FactorKey := ⟨"agb:diesel", "3.2", "FR"⟩
def cropClaim : Claim "1 kg 出荷規格" cv100 := ⟨sysA, sysB⟩

-- Proofs/CropCompare.lean
/-- k_lo の区間（外向き丸め）で成立。
    A は窒素が多い → 上限だけ要る。A は軽油が少ない → 下限だけ要る -/
theorem crop_holds_klo (p : Params)
    (h_n_ub      : p.q kN ≤ 7)
    (h_diesel_lb : 26/10 ≤ p.q kDiesel)
    (h_pest_lb   : 0 ≤ p.hole "pesticide") :
    cropClaim.Holds p := by
  simp [Claim.Holds, Emits, cropClaim, sysA, sysB]
  linarith

/-- k_hi の区間（内向き丸め）に反例がある -/
theorem crop_fails_khi : ∃ p : Params, InBox kHi p ∧ ¬ cropClaim.Holds p := ...

-- 規約の違う系同士は Claim を作れない
example : Claim "1 kg 出荷規格" cv100 := ⟨sysA, sysB_gwp20⟩   -- 型エラー
```

使用仮定は `Deps.lean` のメタ関数で取り出す。定理の証明項を開き、どの局所仮定が参照されているかを列挙する。参照されていても不要な仮定は残り得るので、仮定を1つずつ外して再証明する最小化を Phase 3 で実装する。`simp` によるリスト展開は大きな系では遅くなるため、v0.2 以降で展開済みの形を生成するかを検討する。

## 6. MVP 対象ドメイン

対象は「Agribalyse 3.2 Core に含まれる農産物1品目についての、栽培方式または産地違いの比較」とする。v0.1 はこの比較を手打ちデータで、v0.2 は同じ比較を自動生成で扱う。

### 選定理由

- **相殺が最も効く**：同一品目・同一機能単位なら共有係数が多く、原則3が素直に成立する。設計の核を最小コストで検証できる。
- **開放データが確実に存在する**：[Agribalyse 3.2 Core](https://www.openlca.org/agribalyse-3-2-core-is-now-available-for-free/) は ecoinvent の背景を除去した無償版で、ecoinvent ライセンスなしで使える。
- **穴があることがむしろ都合がいい**：背景除去の結果、すべてのサプライチェーンが閉じていない。この穴をそのまま原則4の試験台にできる。
- **回帰テストが作れる**：同じ比較を openLCA で回し、符号が一致するかを検査できる。不一致はどちらかの前提が暗黙になっている証拠になる。

### 機能単位と相殺の成立条件

機能単位は出荷規格の収穫物量（例：1 kg）に固定する。面積あたりの機能単位は土地管理の機能を比べるときには使われるが、本PJが扱うのは「どちらの製品が低排出か」というクレームなので使わない。

v0.1 の手打ちデータでは、面積あたりの投入量を収量で割って機能単位あたりの活動量にする。収量の扱いは次の2段階とする。

1. **収量が同じと仮定する**：`assume_equal_yield` を明示仮定として依存一覧に載せる。このとき共有資材は完全に相殺される。
2. **収量比を区間で入れる**：収量比 r = Y\_B / Y\_A を区間パラメータとし、「収量が何%変わると結論が反転するか」を出す。

2段階目には注意が2つある。

- 係数と収量比の積が出るため問題は双線形になり、`linarith` では足りない。`nlinarith` か、区間の頂点での場合分け（Bounds.lean の補題）を使う。v0.1 の型は活動量を確定値で持つので、この段階で活動量を `Params` の関数に拡張する。
- 収量が違うと共有資材の活動量差がゼロでなくなり、穴も相殺されなくなる。収量の低い側が A なら上限のない穴が結論を脅かし、反転は r = 1 ちょうどに張り付く。意味のある反転値を出すには、主要資材の穴に proxy の上限が要る。

### v0.2 での多段グラフの扱い

Agribalyse の JSON-LD は、プロセスが別プロセスを呼ぶ多段グラフである。Python 側で技術行列を解くと LCA 計算エンジンの自作になり、非ゴールと矛盾する。そこで openLCA / Brightway の計算結果を受け取る。

- Lean に渡すのは「各単位プロセスの直接排出係数（不確実、pedigree つき）× スケーリング量（確定値）」とする。v0.1 と同じ形のまま扱え、同じプロセスを A と B が使えば係数単位で相殺される。
- スケーリング量の誤差を無視することは `assume_exact_scaling` として依存一覧に載せる。
- Brightway は Python ライブラリなので、取得から生成まで1コマンドに保てる。Agribalyse の JSON-LD を Brightway で読めるかは Phase 2 前に確認する。

## 7. 技術スタック・データ基盤・リポジトリ構成

Mathlib は v0.1 から入れる。記号変数を含む線形不等式の証明に `linarith` が要り、標準ライブラリだけでは原則3〜5を回せないためである。

### 採用技術

- **定理証明**：Lean 4（Lake）＋ Mathlib。ビルドは `lake exe cache get` で取得済みの成果物を使い、import は必要なモジュールだけに絞る。
- **データパイプライン**：Python 3.11+（requests / pydantic / jinja2 / olca-schema）。v0.2 で Brightway を加える。
- **比較実装**：`pipeline/baseline.py`（`fractions`）と `pipeline/z3_check.py`（Z3）。符号一致の回帰テストと、技術ゲートの比較相手を兼ねる。
- **CI**：GitHub Actions で `lake build`、比較実装との符号一致、使用仮定一覧の差分検出を回す。

### データソースとライセンス上の制約

| ソース | 内容 | 扱い |
| --- | --- | --- |
| [Agribalyse 3.2 Core](https://www.openlca.org/agribalyse-3-2-core-is-now-available-for-free/) | 農産物・食品のLCI | **採用**（v0.2）。ecoinvent 背景を除去済みで無償。サプライチェーンに穴が残る |
| [Agribalyse フル版](https://nexus.openlca.org/ws/files/24538) | 同上＋ecoinvent 背景 | **使わない**。無償利用はフランス拠点の学術・農食分野の中小企業等に限定 |
| ecoinvent | 汎用背景DB | **依存しない**。[学術向け無償提供が停止された経緯](https://ask.openlca.org/7218/did-the-requirements-download-agribalyse-recently-change)がある |
| IPCC AR6 | GWP 特性化係数 | 要調査 |
| EXIOBASE / 各国 EPD | 補完用の背景データ | 要調査 |

### リポジトリ構成案

```text
crux/
├── lakefile.toml
├── lean-toolchain
├── Crux/
│   ├── Core/
│   │   ├── Types.lean          # 被覆・証拠・規約・係数キー・製品系・Params・Emits・Claim
│   │   ├── Cancel.lean         # 係数単位の記号的相殺
│   │   ├── Holes.lean          # 下限つき片側区間の穴と条件つき定理
│   │   ├── Coverage.lean       # 片側被覆と非成立確率の上界
│   │   ├── Bounds.lean         # 残差の上下界・双線形の頂点補題
│   │   ├── Deps.lean           # 証明項から使用仮定を抽出するメタ関数
│   │   └── Tactics.lean        # 自動証明・仮定の最小化
│   ├── Data/                   # Python から自動生成（手編集禁止）
│   │   └── CropCompare.lean    # 係数キー・製品系・k ごとの区間・出典ハッシュ
│   └── Proofs/
│       ├── CropCompare.lean    # v0.1：手打ちデータの2系統比較
│       └── CropCompareBench.lean  # v0.2：Agribalyse から自動生成
├── pipeline/
│   ├── fetch_agribalyse.py
│   ├── bw_scaling.py           # Brightway でスケーリング量を算出（v0.2）
│   ├── pedigree.py             # 品質スコア → GSD → k ごとの有理区間（外向き・内向き丸め）
│   ├── normalize.py            # 単位統一・機能単位揃え
│   ├── emit_lean.py            # 関数形のみ生成
│   ├── kstar.py                # Critical k* の二分探索
│   ├── baseline.py             # fractions による比較実装
│   └── z3_check.py             # Z3 による比較実装
├── audit/
│   └── deps_report.py          # 使用仮定を一覧・上界・k* に整形
└── docs/
    └── design.md
```

### 要調査

Phase 1 着手前に確認するのは1点だけで、残りは Phase 1 と並行して進める。v0.1 は公知の概算値をローカルで使って動かす。

- [ ] Phase 1 前：`linarith` が証明項でどの仮定を参照するか（使用仮定の一覧が膨らむか）
- [ ] Phase 2 前：Agribalyse の JSON-LD を Brightway で読めるか
- [ ] Phase 2 前：EXIOBASE の再配布条件と、Agribalyse Core の穴埋めに使えるか
- [ ] 公開前：IPCC AR6 の GWP 係数表を同梱できるか、参照に留めるか

## 8. 開発フェーズと完了条件（DoD）

中止判断ポイントを2か所に置く。Phase 1 末の「技術ゲート」と、Phase 4 の「需要ゲート」である。

| フェーズ | 作業内容 | 完了条件（DoD） |
| --- | --- | --- |
| Phase 0：環境構築 | Lean 4 / Lake / Mathlib キャッシュ、Python 雛形、GitHub Actions | Mathlib を import した空パッケージが CI で `lake build` 成功。キャッシュ込みの所要時間を記録 |
| Phase 1：v0.1 カーネル | Types / Cancel / Holes / Coverage / Bounds / Deps、Agribalyse 1品目の手打ちデータ、baseline.py と z3\_check.py | k\_lo の成立定理と k\_hi の反例定理が `sorry` なしで通り、Critical k\* を挟める。規約の違う比較が型エラーになる。相殺された係数の境界が使用仮定の一覧に現れない。比較実装と符号が一致する |
| **技術ゲート** | 同じ比較の Lean 版と Python＋Z3 版を並べ、第三者に見せる | Lean でなければ得られない出力か検証保証を、具体的に1行以上示せるか。示せなければ Python＋Z3 に切り替える（手法は残す）か中止。残差の幅で結論が出るか、k\* と上界が意味のある値かも判定する |
| Phase 2：v0.2 データ連携 | Agribalyse Core を Brightway で計算し、スケーリング量と直接排出係数から `Data/*.lean` を生成 | 1コマンドで取得・計算・生成・`lake build` が通る。各数値に出典ハッシュが付く。穴の割合を実測し、許容基準を決める |
| Phase 3：v0.3 監査機能 | 自動証明タクティク、仮定の最小化、k\* の自動算出、各係数の反転値、非成立確率の上界 | 任意の2系統に対し、証明可否・k\*・依存する出典ID・未検証仮定・上界を自動出力できる |
| **Phase 4：需要ゲート** | v0.3 の出力を実務者または研究者1名以上に当てる | 「この出力が手作業の何を置き換えるか」に具体的な答えが得られる。**得られなければ中止** |

Phase 4 の当て先候補は、比較LCAの研究者、環境表示を扱う法務担当、EPD・算定の実務者の3種とする。

## 9. 需要仮説と出口

最も確度が高い出口は学術（比較LCAの再現性検証）である。環境表示の法務は、EUで規制の後押しが弱まったため評価を下げる。

| 対象 | 見込み | 根拠 |
| --- | --- | --- |
| 学術（比較LCA論文の査読・再現性検証） | 高 | 不確実性下で比較LCAから何を結論できるかは[今も論点](https://agris.fao.org/search/fr/records/65df95807c7033e84bee3f9e)で、機械証明の先行実装は見つからない。v0.2〜v0.3 で論文・ワークショップ発表を狙える |
| 環境表示の法務・コンプライアンス | 中 | Green Claims Directive は2026年11月4日の作業計画で[撤回方針](https://www.loyensloeff.com/insights/news--events/news/esg-update-green-claims-directive-set-to-be-withdrawn-but-anti-greenwashing-rules-remain/)が示された。一方で EmpCo 指令は[2026年9月から適用](https://cms.law/en/deu/legal-updates/the-eu-green-claims-directive-where-are-we-now-and-what-s-next)され、UCPD による執行も続く。事前検証の義務化という追い風は消えた |
| EPD / CBAM / Scope 3 の通常算定 | 低〜中 | ボトルネックは一次データ収集・PCR解釈・係数マッピングで、比較の証明ではない |

## 10. 想定リスクと対策

最大のリスクは需要側、次が区間幅と被覆の上界で、後の2つは Phase 1 の技術ゲートで白黒がつく。

| リスク | 内容 | 対策 |
| --- | --- | --- |
| 需要の不在 | 生化学ドメインでは「仮定監査を要求する主体がいない」ことで止まった | Phase 4 を中止判断ポイントとして先に置く。機能を増やしてから探す順序にしない |
| Lean の優位が示せない | 使用仮定の抽出を自前実装にしたため、Z3 との差が小さくなった | 技術ゲートで判定する。切り替えても手法は成果として残る |
| 区間幅の爆発 | 区間演算の結果は[幅が広すぎて実用上意味をなさないことがある](https://nottingham-repository.worktribe.com/OutputFile/4370777) | 係数単位の相殺（原則3）。残差の幅が実用に足るかは技術ゲートで判定する |
| 上界が大きすぎる | 使う境界が多いと非成立確率の上界が大きくなり、確率としては何も言えない | 主出力を Critical k\* にする。上界は隠さず出す |
| 使用仮定の過大列挙 | 証明項が不要な仮定まで参照すると一覧が膨らむ | 仮定を1つずつ外して再証明する最小化（Phase 3） |
| 生成器・外部計算の誤り | 数値が元データを正しく写しているか、スケーリング計算が正しいかは Lean の保証外 | 出典ハッシュ、比較実装との符号一致、生成の再実行で突き合わせる |
| 収量差で相殺が崩れる | 収量が違うと共有資材も穴も相殺されなくなる | 収量同一を明示仮定にし、収量比を入れる段階で主要資材の穴に proxy 上限を付ける |
| 負の排出の見落とし | 生物由来投入物や控除で穴の係数が負になる | 該当入力では下限0を既定にせず、生成器が警告して明示指定を求める |
| 開放データの被覆率不足 | 穴が多すぎれば「下界」が無意味になる | Phase 2 で穴の割合を実測し、上限を許容基準にする |
| ライセンス条件の変更 | Agribalyse の無償条件は過去に変わっている | 取得済みデータは再配布せず、取得スクリプトと版の固定情報だけを置く |
| Mathlib によるビルド肥大 | v0.1 から依存するためビルドが重くなる | キャッシュ取得と、必要モジュールだけの import |
| 証明の実行時間 | 事実が増えると型チェックと `simp` によるリスト展開が遅くなる | 品目単位でモジュールを分割し、展開済みの形の生成を検討する |
| 比較対象の不成立 | 機能単位や計上規約の違う2系統を比べる | 機能単位と規約を型の添字にし、`Claim` を作れないようにする |

## 出典

| 出典 | どの判断を支えるか |
| --- | --- |
| [Agribalyse 3.2 Core is now available for free（openLCA）](https://www.openlca.org/agribalyse-3-2-core-is-now-available-for-free/) | ecoinvent 背景の除去と、サプライチェーンが閉じないこと（§6・原則4） |
| [Open Licence 2.0 と Agribalyse の特別条項（openLCA Nexus）](https://nexus.openlca.org/ws/files/24538) | フル版の無償利用の限定条件（§7） |
| [Agribalyse の入手条件変更（openLCA フォーラム）](https://ask.openlca.org/7218/did-the-requirements-download-agribalyse-recently-change) | 無償提供条件が過去に変わったこと（§7・§10） |
| [Dependent presampling による比較LCAの不確実性評価（Int J LCA, 2018）](https://link.springer.com/article/10.1007/s11367-018-1444-x) | 独立サンプリングの過大評価と、数値側の課題がほぼ片付いたこと（§2） |
| [帰属・帰結LCAの不確実性源のレビュー（Int J LCA, 2020）](https://link.springer.com/article/10.1007/s11367-019-01663-1) | 区間・ファジー区間演算が既知の手法であること（§2） |
| [Numerical Approaches Towards Life Cycle Interpretation（Heijungs & Kleijn, 2001）](https://scholarlypublications.universiteitleiden.nl/access/item%3A2728785/view) | 比較分析・判別分析の定式化（§2） |
| [比較LCAの原理と記法（Int J LCA）](https://link.springer.com/article/10.1007/s11367-020-01851-4) | 比較LCAの数学的記法が少ないという現状（§2） |
| [Quantified Uncertainties in Comparative LCA: What Can Be Concluded?（2018）](https://agris.fao.org/search/fr/records/65df95807c7033e84bee3f9e) | 不確実性下の比較LCAの結論の導き方（§2・§9） |
| [区間データの統計量と演算幅（University of Nottingham）](https://nottingham-repository.worktribe.com/OutputFile/4370777) | 区間演算の幅が実用上無意味になりうること（§10） |
| [Isabelle/SACM によるモデルベース保証ケース](https://arxiv.org/pdf/2009.12154) | 証明支援系による保証ケースが既に実装済みであること（§2） |
| [DIDEO への証拠型定義の追加（Stud Health Technol Inform, 2017）](https://ebooks.iospress.nl/pdf/doi/10.3233/978-1-61499-830-3-960) | 証拠分類を自作すべきでないこと（§2） |
| [Green Claims Directive set to be withdrawn（Loyens & Loeff）](https://www.loyensloeff.com/insights/news--events/news/esg-update-green-claims-directive-set-to-be-withdrawn-but-anti-greenwashing-rules-remain/) | 2026年11月4日の撤回方針と、手続完了までは形式上係属すること（§9） |
| [The EU Green Claims Directive – where are we now（CMS）](https://cms.law/en/deu/legal-updates/the-eu-green-claims-directive-where-are-we-now-and-what-s-next) | EmpCo 指令が2026年9月から適用されること（§9） |

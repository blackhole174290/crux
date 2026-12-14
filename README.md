# Crux

LCA の比較クレーム「A は B より排出が少ない」が、どの証拠と仮定に懸かっているかを機械的に検証する。

主な出力は、クレームの成否、Critical k\*（全係数を同時に不利側へ振っても結論が覆らない余裕）、依存する証拠と仮定の一覧、各係数の反転値、非成立確率の上界（条件付き）。
排出量の絶対値は出さない。設計の詳細は [docs/design.md](docs/design.md)（基本設計書 v2.1）を参照。

## 現在の状態：Phase 0（環境構築）

| 部分 | 状態 |
| --- | --- |
| `Crux/Core/Types.lean` `Crux/Core/Example.lean` | Lean 4.36.0（Mathlib なし）でコンパイル確認済み。規約・機能単位の違う比較が型エラーになることも確認済み |
| `Crux/Smoke.lean` | Mathlib の `linarith` を使う。CI で初めて確認する |
| `pipeline/` | テスト8件が通過（fractions の比較実装、Critical k\*、反転値、Z3 との一致） |

Phase 0 の完了条件は、CI の `lean` と `python` の両方のジョブが通ること。

## 構成

```text
crux/
├── lakefile.toml / lean-toolchain   # Lean 4.36.0・Mathlib v4.36.0 に固定
├── Crux.lean
├── Crux/
│   ├── Core/Types.lean     # 型の骨格：Params・Emits・Claim.Holds
│   ├── Core/Example.lean   # 最小の例（数値は仮値）
│   └── Smoke.lean          # Mathlib の動作確認
├── pipeline/               # Python：比較実装・k* 探索・（今後）データ生成
│   ├── crux_pipeline/
│   │   ├── model.py        # データモデル（Lean の型と対応）
│   │   ├── baseline.py     # fractions による比較実装
│   │   ├── kstar.py        # Critical k*・反転値・非成立確率の上界
│   │   └── z3_check.py     # Z3 による比較実装
│   └── tests/
├── docs/design.md          # 基本設計書 v2.1
└── .github/workflows/ci.yml
```

## セットアップ

Lean：

```sh
curl https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh -sSf | sh
lake exe cache get   # Mathlib のビルド済みファイルを取得（ソースからのビルドは数時間かかる）
lake build
```

Python：

```sh
cd pipeline
pip install -e ".[z3,dev]"
pytest -q
```

## 次の一手（Phase 1）

1. `linarith` が証明項でどの仮定を参照するかを確かめる（`Smoke.lean` の2つ目の例で、`h_lb` が参照されるか）
2. `Crux/Core/Deps.lean`：証明項から使用仮定を列挙するメタ関数
3. `Example.lean` の成立定理と反例定理（Critical k\* を挟む形）
4. Agribalyse 3.2 Core の1品目を手打ちデータで定義

## 方針

- 取得したデータはコミットしない。取得スクリプトと版の固定情報だけを置く。
- 境界は axiom にせず、定理の局所仮定として上限・下限を別々に受け取る。
- ライセンスは未定（Mathlib と同じ Apache-2.0 が候補）。

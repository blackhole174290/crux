# Agribalyse 3.2 Core から比較データを作る

小麦（有機 vs 慣行、飼料用、農場出口 1 kg）の比較を、Agribalyse 3.2 Core の実データで作る手順。
データそのものはライセンス方針により、このリポジトリには入れない。

## 用意するもの

1. **Agribalyse 3.2 Core**：[openLCA Nexus](https://nexus.openlca.org/database/Agribalyse) から zolca 形式でダウンロード（無料、要アカウント）。zolca は zip なので、任意の場所に展開する。
2. **Apache Derby 10.17.1.0** の jar 3つ（derby・derbyshared・derbytools）：Maven Central から入手。zolca の中身は Derby 10.17 のデータベースで、それより古い Derby では開けない。

   | jar | SHA-1 |
   | --- | --- |
   | derby-10.17.1.0.jar | e90e61e8ee731614a9bafd3d81155e09fff5e80c |
   | derbyshared-10.17.1.0.jar | e6eac60d1b80b3781dff97ccef88fa131043f2a5 |
   | derbytools-10.17.1.0.jar | 6d1a4e5e0f5c26516abbba85ece081506b9ad2e1 |

3. Java 21 以上、Python の追加依存（`pip install -e ".[agribalyse]"`）。

## 手順

```sh
# 1. 行列計算に要る表を書き出す（数十秒）
python agribalyse/export_graph.py --db 展開先/ --jars jarの場所/ --out 作業/graph

# 2. Core 内のサプライチェーンを bw2calc で解き、比較データ（JSON）を作る
python agribalyse/solve.py --graph 作業/graph --out 作業/out

# 3. 両方向の主張を判定する
python agribalyse/analyze.py 作業/out/wheat_claim.json
```

## 何をしているか

- **範囲**：比較対象の2プロセスから辿れる Core 内のプロセス（小麦では356個）。技術行列は bw2calc が解く（設計書 §6「v0.2 での多段グラフの扱い」）。
- **係数**：各プロセスの温室効果ガス排出 × EF 3.1 Method (adapted) / Climate change の換算係数。不確実性は Agribalyse に記録された対数正規分布の幾何標準偏差（pedigree 換算済み）を使う。
- **活動量**：出荷 1 kg を作るときの各プロセスのスケーリング量。確定値として扱う（`assume_exact_scaling`）。
- **穴**：Core 内に供給元がない投入（ecoinvent 由来の電力・燃料・農薬・輸送など）。下限0の片側区間。

## 既知の限界

- 三角分布の排出（小麦では17件）は、今は幅のない確定値として扱っている。
- 有機側（`Soft wheat grain, organic, animal feed`）は、22の有機農家事例を等しい重みで平均した集約プロセス。フランス有機の平均を代表するものではない。
- 結果は openLCA 自身の計算とはまだ突き合わせていない。

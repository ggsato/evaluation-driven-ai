# Evaluation-Driven AI

**評価から学ぶAI**

A research repository for evaluating AI-generated hypotheses and using the results to learn how to solve problems better.

データや観測から仮説を考え、仮説を評価・検証し、問題解決につなげる方法を研究するリポジトリです。実験コード、評価器、基準手法、実行結果を公開します。

現在はレンタル自転車の人工市場を対象に、観測実績と整合する異なる需要仮説を評価する実装を利用できます。汎用AIフレームワークではなく、対象ごとに実験を追加する研究リポジトリです。

## Quick Start

Python 3.10以上を用意してください。以下の三つの操作はPython標準ライブラリだけで動作します。AIモデル、GEPA、GPU、APIキーは不要です。

```bash
git clone https://github.com/ggsato/evaluation-driven-ai.git
cd evaluation-driven-ai
python studies/001-bicycle-rental/experiments/evaluate.py demo
```

### 1. 同じ観測から異なる仮説を評価する

ある貸出場所には毎日6台の自転車があり、200日の観測のうち162日で6台すべて貸し出されました。実際の希望者が6人だったのか、もっと多かったのかは、貸出実績だけでは分かりません。

デモでは同じ観測実績に整合する三つの需要仮説を作り、自転車を増やした場合の平均貸出台数を計算します。

```
Hypothesis  mean rentals at 6, 8, 11 bikes
H1          5.645  5.645  5.645
H2          5.645  7.265  7.265
H3          5.645  7.265  9.695
Different service profiles: 3
Strict score: 1.000
```

すべて数学的に有効でも、どの仮説が本当かは分かりません。異なる仮説が判断を変える可能性を、数値で確認できます。

### 2. 自分で仮説を評価する

[サンプルJSON](studies/001-bicycle-rental/experiments/examples/hypotheses.json) の需要分布を変更し、日数・観測実績との一致・仮説間の貸出見込みの違いを評価できます。

```bash
python studies/001-bicycle-rental/experiments/evaluate.py score --case T01 --input studies/001-bicycle-rental/experiments/examples/hypotheses.json
```

評価結果には各仮説の整合性、予測される貸出、エラー内容とスコアが含まれます。スコアは原因の正しさ、現実の需要、最良の経営判断を保証しません。

### 3. 過去のAI実験の結果を再評価する

```bash
python studies/001-bicycle-rental/experiments/evaluate.py replay
```

保存した原本8ファイルのバイト数・SHA-256を検証し、実験007・008の実際のAI出力を元のPython評価器で再採点します。保存済み評価と異なる場合はエラーになります。新たなモデル推論は行いません。

## AIを使った実験

ローカルでOpenAI互換APIを提供するモデル（先行実験ではLM Studioとgpt-oss-20b）を用意すれば、仮説生成・フィードバック・評価を実行できます。GEPAによる改善実験も収録しています。

| 実験 | できること |
| --- | --- |
| 005 / 006 | 観測データに対する仮説生成と、数値付き仮説の生成 |
| 007 | AIが生成した仮説をPythonで採点し、結果をAIに返して再生成する |
| 008 | GEPAで指示を改善し、別の人工市場で元の指示・改善後・数理的基準手法を比較する |

セットアップ、実行コマンド、出力先、依存関係は [実験の実行手順](studies/001-bicycle-rental/experiments/README.md) を参照してください。

## 何が分かったか

| 実験 | 結果 |
| --- | --- |
| 007 | 初回1.000、フィードバック後0.333。改善の指示を出しても逆に悪化する例。 |
| 008 | 最終評価の厳密スコア：初期75%、GEPA改善後100%、数理的基準手法100%。 |
| 008の事後診断 | JSONの数値型だけを補正すると初期・改善後とも100%。仮説生成能力自体の改善は確認できなかった。 |

これらは人工市場の小規模な実験結果です。実市場の需要推定、因果推論、事業上の効果、AIの一般的な優位性は実証していません。

詳細は [M0研究報告](studies/001-bicycle-rental/reports/M0_findings.md) と [Experiment 008](studies/001-bicycle-rental/experiments/008_findings.md) を参照してください。

## Studies

| ID | 研究 | 実装・公開結果 |
| --- | --- | --- |
| [001 — Bicycle Rental Market](studies/001-bicycle-rental/README.md) | レンタル自転車の利用を増やすには、何を知ればよいのか？ | オフライン評価・再採点、AI仮説生成、GEPA実験 |

- [研究ロードマップ](ROADMAP.md)
- [評価・再現性のルール](docs/research_principles.md)
- [テスト・再現環境](studies/001-bicycle-rental/environment.md)

[Optimization Alchemist / 株式会社TMT](https://kenkoichiban.jp/optimization_as_measurement) — AI Evaluation & Applied R&D に対応するOpen Research。2026-12-22 開始。

ライセンスは未決定です。公開閲覧可能であることはコード・データ・文章の再利用許諾を意味しません。

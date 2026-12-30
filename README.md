# Evaluation-Driven AI

**評価から学ぶAI**

Open research on evaluating problem-solving methods and learning from the results.

データや観測から仮説を考え、仮説を評価・検証し、問題解決につなげる研究リポジトリです。

具体的な課題を設定した個別研究（Study）ごとに、観測データ、解決方法、評価器、比較手法、実験結果を公開します。人間が考えた方法、数理モデル、生成AIを、同じ情報と評価条件の下で比較することを目指します。

## Quick Start — 現在利用できるもの

現在は一つのStudyを実行できます。汎用の共通CLIはまだ実装していません。

### 1. 研究対象を選ぶ

| Study | 課題 | 使用するデータ |
| --- | --- | --- |
| [001 — Bicycle Rental Market](studies/001-bicycle-rental/README.md) | 自転車を借りたくても借りられなかった人は、どれくらいいるのか？ | 人工市場の観測データ |

まず各StudyのREADMEで、何を知りたいのか、どのようなデータ・仮説・評価を使うのかを確認してください。実験の背景と評価結果の意味も、そこに記載しています。

### 2. リポジトリを取得し、実験を試す

Python 3.10以上が必要です。Study 001のオフラインデモはモデルサーバー・外部パッケージ不要で実行できます。

```bash
git clone https://github.com/ggsato/evaluation-driven-ai.git
cd evaluation-driven-ai
python studies/001-bicycle-rental/experiments/evaluate.py demo
```

このデモは、毎日6台を置いた人工市場で、同じ貸出実績を説明する複数の需要仮説と、追加配置による利用見込みを比較します。自分で仮説を入力して検証する `analyze` も利用できます。AIモデルは必要ありません。

[実行方法・自分で仮説を評価する方法・実行結果の読み方 →](studies/001-bicycle-rental/README.md#quick-start)

追加観測で未知をどれだけ減らせるかを比較する実験009も実行できます。

```bash
python studies/001-bicycle-rental/experiments/experiment009.py
```

[人工市場・評価条件・生成AIとの比較方法](studies/001-bicycle-rental/experiments/009_plan.md)

M2の実験012は、配置の台数・観測期間・知識を使った次の判断について、事業価値を時間順に評価する数理比較です。既定条件の5,040比較を実行し、結果と問題解決への教訓を研究報告書に整理し、M2を完了しました。

```bash
python studies/001-bicycle-rental/experiments/experiment012.py
```

[実験012の研究報告書（M1の延長から段階的に説明）](studies/001-bicycle-rental/reports/M2_experiment012.md) · [実験条件・実行手順](studies/001-bicycle-rental/experiments/012_plan.md)

## Planned capability — 将来実現したいこと

異なる研究対象やデータを用いながら、同じ評価の仕組みで仮説と問題解決方法を比較できるようにすることを目指します。人工環境では真値を使った検証、現実の公開データでは独立した証拠や追加観測による検証を行います。

各Studyが提供するものは以下のとおりです。

- 研究の問い、観測データ、分かっていること・分からないこと
- 課題に応じた仮説や解決方法
- 事前に定義した評価方法・基準手法
- 比較結果、新しく得られた知識、残された未知

解決方法そのものを共通化する必要はありません。人間の提案、従来手法、AI支援、GEPA等による改善を、対象に適した評価で比較できることが目標です。

### Future Quick Start（CLI構想・未実装）

以下は将来的な使用イメージであり、現時点では実行できません。

```bash
# 利用可能な研究対象を一覧表示
python -m eda list

# 課題・データ・評価条件を確認
python -m eda describe bicycle-rental

# 基準手法とAIの解決方法を評価
python -m eda evaluate bicycle-rental --method baseline
python -m eda evaluate bicycle-rental --method ai

# 共通の評価条件における結果・学んだこと・限界を比較
python -m eda compare bicycle-rental
```

この共通インターフェースは、まず具体的なStudyを実施し、他の研究対象にも共通して必要になる機能を見つけた段階で設計します。評価スコアが高ければ新しい知識を獲得したことになる、とは考えません。

M3では、事前固定した条件で最初の事業構造モデルV0を生成し、内部検査を行いました。[初版の事業評価報告書](studies/001-bicycle-rental/reports/M3/013_V0_business_assessment.md) · [研究ロードマップ](ROADMAP.md#m3--事業構造の探求)。[ニューヨークのCiti BikeによるV0照合](studies/001-bicycle-rental/reports/M3/013_T02_NYC_business_assessment.md) で実際の変遷と構造の不足を整理しました。[V1への改訂と同資料での比較（T03a）](studies/001-bicycle-rental/reports/M3/013_T03_V1_business_assessment.md) を実施し、判断条件・会計・記録構造の変化を確認しました。独立確認・実介入効果の検証は未実施です。

## Research

- [Studies — 個別研究](studies/README.md)
- [研究ロードマップ](ROADMAP.md)
- [評価・再現性のルール](docs/research_principles.md)

[Optimization Alchemist / 株式会社TMT](https://kenkoichiban.jp/optimization_as_measurement) — AI Evaluation & Applied R&D に対応するOpen Research。2026-12-22 開始。

ライセンスは未決定です。公開閲覧可能であることはコード・データ・文章の再利用許諾を意味しません。

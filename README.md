# Evaluation-Driven AI

**評価から学ぶAI**

Open research on evaluating problem-solving methods and learning from the results.

**Purpose — 何を変えると、現実が良くなるのかを明らかにする。**

現実を観測し、何が分かり、何がまだ分からないかを整理する。改善案を考え、実行した結果を評価し、次の判断につなげる研究です。

事業を対象とするStudyの最終成果物は、何を改善すべきか、その理由・根拠・判断の条件を説明する事業評価報告書です。モデルやAIの開発は手段であり、それ自体を目的としません。

具体的な課題を設定した個別研究（Study）ごとに、観測データ、解決方法、評価器、比較手法、実験結果を公開します。人間が考えた方法、数理モデル、生成AIを、同じ情報と評価条件の下で比較することを目指します。

## Philosophy — 改善の三つの方向

小売業を例にすると、本研究の根本思想は次の三つです。

> 売れるものを売ること。売れる環境をつくること。そして、何を売る事業なのかを考え直すこと。

| 方向 | 問い |
| --- | --- |
| Adapt — 市場に適応する | 何が求められているかを観測し、必要なものを必要なときに提供するには？ |
| Improve — 事業の仕組みを改善する | 品揃え・供給・接客などを工夫し、顧客に価値が届く環境をつくるには？ |
| Rethink — 事業そのものを問い直す | 誰に何を提供する事業なのか。もっと価値のある事業のあり方はないか？ |

市場を自然現象のように観測することから始める。売上は顧客の需要だけで決まるわけではなく、品揃え、在庫、価格、顧客との接点など、自分たちの行動にも左右される。売れた事実だけでは、売れなかった需要や売れた理由は分からない。

だから、何をどれだけ提供すれば何が観測できるかを設計し、変化に気づいて対応できる仕組みをつくる。購入理由をすべて解明する必要はない。接客や商品紹介などの介入も選択肢に含め、その効果と費用を評価する。

三つの方向に固定の順序や優劣はない。現状維持も含め、どの方向に改善する価値があるのかを評価する。これは小売業を例にした研究原則であり、個々の事業における効果を実証したものではない。

## Research Framework — 評価から改善する仕組み

| 責務 | 問い | 成果 |
| --- | --- | --- |
| Macro — 判断 | 何を変えると事業が良くなるか？ | 事業価値、改善計画、判断の条件、事業評価報告書 |
| Meso — 知識 | 何が分かり、何を確かめる必要があるか？ | 観測設計、推定、仮説、介入効果、根拠と不確実性 |
| Micro — 実行・観測 | どう実現するか。実際に何が起きたか？ | 現場の工夫、実行結果、観測記録 |
| Meta — 循環の評価 | この改善の仕組み自体は適切か？ | 方法・評価・事業モデルの見直し |

Macroで計画し、Microで実行・観測し、Mesoで知識を更新し、Macroで次の判断を行う。複雑な分析はMesoに閉じ込め、Macroは人が理解し、議論し、判断できる粒度を維持する。重要な不確実性や根拠は隠さない。

Metaではこの循環を俯瞰する。内部Metaループでは観測・分析・判断の方法を評価して改善する。外部Metaループでは事業モデル、目的、評価の枠組み自体を問い直す。AIの評価スコア、知識の増加、事業価値の改善は区別する。

## Quick Start — 現在利用できるもの

現在はStudy 001の実験を実行できます。Study 002は設計段階です。汎用の共通CLIはまだ実装していません。

### 1. 研究対象を選ぶ

| Study | 課題 | 使用するデータ |
| --- | --- | --- |
| [001 — Bicycle Rental Market](studies/001-bicycle-rental/README.md) | 自転車レンタル事業をどう改善するか？ | 人工市場、Citi Bikeの公開資料 |
| [002 — Retail Business Evaluation](studies/002-retail-business-evaluation/README.md) | 小売店で何を変えると、どれだけ利益が増えるか？ | 設計中・公開データ未選定 |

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

将来の利用者は、研究対象を選び、現状を評価し、改善案を比較し、判断に使える報告書を得る。新しい観測結果を追加すれば、同じ問いを再評価できるようにする。

以下は小売事業を例にした将来的な使用イメージであり、コマンド名・引数・入出力の仕様は未確定です。現時点では実行できません。

```bash
# 研究対象を選び、課題・データ・評価条件を確認
python -m eda list
python -m eda describe retail-business

# 現状を評価し、改善計画と必要な観測を設計
python -m eda assess retail-business
python -m eda plan retail-business

# 同じ条件で基準手法とAI支援の方法を評価・比較
python -m eda evaluate retail-business --method baseline
python -m eda evaluate retail-business --method ai
python -m eda compare retail-business

# 経営者が判断に使える事業評価報告書を作成
python -m eda report retail-business

# 実行後の観測を取り込み、知識と計画を再評価
python -m eda review retail-business --input observations.json
```

例えば、補充頻度の変更、商品紹介、独自商品の導入、現状維持を比較し、効果・費用・不確実性・実行前に必要な観測を報告する。現時点の証拠が不十分なら、判断を留保する。計画の評価と実行後の効果の確認を混同せず、未実施の施策の効果を事実として記録しない。

比較には二つの目的がある。改善案を事業価値で比較することと、同じ情報・条件で改善案を作る方法（人間、従来手法、数理モデル、AIなど）を比較することである。評価結果を使って方法を改善する研究では、基準と改訂版を保存し、必要に応じて独立評価を行う。GEPAやAIエージェントは、そのための選択肢であり必須ではない。

CLIは意思決定を支援するもので、現場の施策を自動実行することは前提としない。この共通インターフェースは具体的なStudyから再利用可能な機能を見つけた段階で設計し、先に汎用化しない。

## Research Status — 2026年末の到達点

| Study | リポジトリで確認できる到達点 |
| --- | --- |
| 001 — M0〜M2 | 人工市場の仮説評価、追加観測の価値、時間を伴う意思決定の比較を実施・報告 |
| 001 — M3 | V0生成・固定、Citi Bike公開資料との照合、V1への改訂・比較、責務分離、初回Macroサイクル（014）を記録。015の年間計画・予測・因果仮説評価は計画段階 |
| 002 — M0 | 事業価値モデル、知識インターフェース、事業評価報告書、データ要件の初期設計を作成。実データでの効果検証・実装は未実施 |

[M3の事業評価報告書](studies/001-bicycle-rental/reports/M3/README.md) · [Experiment 015の計画](studies/001-bicycle-rental/experiments/015_plan.md) · [Study 002の設計](studies/002-retail-business-evaluation/README.md)

M3における独立確認、実介入の効果検証、地方都市との比較は未実施です。共通CLIやMetaループの自動化も未実装です。2027年は個別研究を通じて、観測・計画・評価・知識更新の循環と方法改善の実用性を確かめます。

## Research

- [Studies — 個別研究](studies/README.md)
- [研究ロードマップ](ROADMAP.md)
- [評価・再現性のルール](docs/research_principles.md)

[Optimization Alchemist / 株式会社TMT](https://kenkoichiban.jp/optimization_as_measurement) — AI Evaluation & Applied R&D に対応するOpen Research。2026-12-22 開始。

ライセンスは未決定です。公開閲覧可能であることはコード・データ・文章の再利用許諾を意味しません。

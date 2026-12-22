# Evaluation-Driven AI

**評価から学ぶAI**

Open research since 2026-12-22 (Winter Solstice)

Research on learning from evaluation to help solve problems — through observation, modeling, hypotheses, verification, and improvement.

## 目的（Purpose）

まだ分かっていない大切なことを見つけ、AIとともに仮説を考え、確かめ、問題を解決する力を高める方法を研究します。

## 成果物（Output）

何を調べ、何を試し、何が分かり、それがどのように問題解決に役立ったのかを、誰もが確かめられる研究記録と実験の仕組みを作ります。

## 研究の問い（Research Question）

**How can AI learn from evaluation to help us solve problems better?**

モデルで説明できたと思っていても、現実にはまだ分かっていないことがあります。事業計画と実績、予測と観測、期待した動作と実際の動作の差異は、新しい知識を得るための手がかりです。差異だけでなく、観測の限界や、変化していない問題も扱います。

ここでいう「学ぶ」は、AIモデルの再学習に限りません。新しい事実や知識の獲得、仮説の修正、推論・観測・評価方法の改善も含みます。

## Philosophy and Methodology

> Better conversations, before it’s urgent.
>
> Making structural limits visible — so decisions stay calm.

**Optimization as Measurement**

大切なのは、最適解を求めることだけではなく、現実の制約、余裕、分からないことを理解することです。

評価には二つの役割があります。

| 役割 | 問い |
| --- | --- |
| 問題の評価（Evaluation of the problem） | 何に取り組むべきか？ |
| 解決方法の評価（Evaluation of the solution） | どのように解決するか？ |

本研究は後者を中心とし、必要に応じて前者と連携します。事業価値に関係する変数や制約から研究の問いを絞ることは有効ですが、事業モデルを作ること自体は本研究の必須条件ではありません。

### 関連するOpen Research

| 研究 | 主な役割 |
| --- | --- |
| [Totsu（凸）](https://github.com/ggsato/totsu) | 数理最適化を使って、構造、制約、余裕、柔軟性を測る。 |
| **Evaluation-Driven AI** | 評価から知識を獲得し、問題解決につなげる。 |
| [明野データ実験フィールド](https://akeno-data-field.kenkoichiban.jp/) | 現実の世界を観測し、データ取得・通信・エッジ技術を実証する。 |

それぞれ独立した研究であり、必要に応じて連携します。Evaluation-Driven AIはTMTの専門領域「AI Evaluation & Applied R&D」に対応するOpen Researchです。

[Optimization Alchemist / 株式会社TMT](https://kenkoichiban.jp/optimization_as_measurement)

## 進め方（Approach）

観測する → 評価する → 仮説を考える → 確かめる → 改善する。

そして、何が新しく分かり、何がまだ分からないかを記録して次の問いにつなげます。

解決方法はあらかじめ決めません。数理モデル、統計、データ分析、人間の判断、生成AI、GEPAなどを、必要に応じて比較・利用します。評価スコアが上がったことと、問題解決の能力が高まったことは区別します。

## Studies（個別研究）

| ID | 研究 | 状態 |
| --- | --- | --- |
| [001](studies/001-bicycle-rental/README.md) | Bicycle Rental Market — レンタル自転車の利用を増やすには、何を知ればよいのか？ | 先行実験の整理・次の実験の設計 |

最初から汎用的なシステムを作るのではなく、具体的な対象を一つずつ研究します。共通する方法や評価基盤は、実験から必要性が確認できた段階で整備します。

- [ロードマップ](ROADMAP.md)
- [方法論](docs/methodology.md)
- [研究原則](docs/research_principles.md)
- [個別研究の管理](studies/README.md)
- [研究移行記録](studies/001-bicycle-rental/migration.md)

## 基本原則（Principles）

**目的と成果物は、小学6年生でも理解できる言葉で定義する。**

研究中に迷ったら、次の問いに立ち返ります。

- 今まで分からなかった大切なことが分かるようになったか？
- 本当にそうなのか、確かめられるか？
- 問題解決に役立つか？

**目的はシンプルに。方法は自由に。評価は厳密に。品質は継続的に高める。**

## 公開方針

実験の成功・失敗を問わず、公開可能な研究記録と再現条件を残します。人工環境の結果を実世界の実証として扱いません。

ライセンスは未決定です。公開閲覧可能であることは、コード・データ・文章の再利用許諾を意味しません。外部資料は利用条件を確認します。

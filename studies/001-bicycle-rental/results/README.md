# Results

## Recorded experiment outputs

`prior/` に2026-12-21の実験005〜008の実行結果を保存している。原本のJSONは改変せず、取得元・バイト数・SHA-256を [manifest.json](prior/manifest.json) に記載している。

| 実験 | 原本 |
| --- | --- |
| 005 | [初回結果](prior/005/experiment005_result.json) |
| 006 | [追加指示を与えた結果](prior/006/experiment005_result.json)（元のファイル名・内部IDは005） |
| 007 | [2回の仮説生成・評価](prior/007/experiment007_20261221_195917_257580.json) |
| 008 | [GEPA・最終比較評価](prior/008/experiment008_20261221_201356_301031.json) |

試験用データは人工市場。実顧客データや個人情報ではない。今回の公開準備では認証情報・ローカル固有パスの明らかな混入がないかも確認した。完全な秘密情報検査を保証するものではない。

オフラインで原本・評価結果を再検証するには、リポジトリのルートから次を実行する。

```bash
python studies/001-bicycle-rental/experiments/evaluate.py replay
```

新たなライブ実行結果は原本と混ぜない。結果の公開可否、設定、環境、評価条件を確認してから追加する。

## Experiment 012 — M2の正式比較

2026-12-23の既定条件（5,040比較）の正式結果を受領し、原本ZIPを改変せず収録した。

- [原本ZIP](012/EDA_Experiment012_Results.zip)：result.json、summary.csv、timeline.csv。
- [manifest.json](012/manifest.json)：原本SHA-256、設定、ソースのハッシュと再現確認。
- [研究報告書](../reports/M2_experiment012.md)：M1と同じ一例から段階的に比較を広げる。

012の新規実行は [実験条件](../experiments/012_plan.md) に従い、日時付きの `local_runs/012/` へ保存する。正式原本は上書きしない。

## Experiment 013-P1 — M3 V0

[実行記録](013/run_record.json) · [固定検算結果](013/check013_result.json) · [補足Schema検査](013/supplemental_schema_check.json) · [独立AI評価](013/independent_review.md) · [事業評価報告書](../reports/M3/013_V0_business_assessment.md)。V0原本は [models/v0](../models/v0/) に保全。現実の照合・モデルの改訂は別工程。

## Experiment 013-P1 — M3-T02 Citi Bike

[照合検算](013_t02/documentary_checks.json) · [実行記録](013_t02/run_record.json) · [事業評価報告書](../reports/M3/013_T02_NYC_business_assessment.md)。D資料は [証拠台帳](../evidence/013_D_nyc_claims.json)。V0と元の内部検査原本は未変更。

## Experiment 013-P1 — M3-T03a V1

[比較結果](013_t03/comparison.json) · [実行記録](013_t03/run_record.json) · [事業評価報告書](../reports/M3/013_T03_V1_business_assessment.md)。同じK/Dと人工診断による構造比較。独立Hは留保。

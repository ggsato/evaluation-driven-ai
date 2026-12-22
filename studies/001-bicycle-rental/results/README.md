# Results

## Prior experiments — recorded outputs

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

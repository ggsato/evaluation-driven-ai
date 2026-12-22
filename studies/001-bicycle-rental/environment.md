# Environment and Reproduction

> 旧Adaptive Intelligenceから引き継いだ先行実験の環境記録。現在は先行ソースと保存済み結果を移行済み。オフライン実行は標準ライブラリだけで動作する。

2026-12-21時点の初期探索環境。既存の実験は別のローカル作業領域で実行された。以下は当時の環境記録とライブ実行の参考条件である。ライブ推論・GEPA探索の再実行は未実施。

## 今回の再検証

- Python 3.12.16（移行作業環境）で007・008自己テスト、オフラインデモ、スコア、保存済み評価の再採点、5件のテストが成功。
- オフライン操作の必要条件はPython 3.10以上のみ。追加パッケージ、モデルサーバー、GPUは不要。
- 保存済み出力の再採点が一致したことは、当時のモデル推論を再実行したことを意味しない。

```bash
python studies/001-bicycle-rental/experiments/experiment007.py --self-test
python studies/001-bicycle-rental/experiments/experiment008.py --self-test
python studies/001-bicycle-rental/experiments/evaluate.py replay
python -m unittest discover -s studies/001-bicycle-rental/tests -v
```

## 当時の構成

| 項目 | 設定 |
| --- | --- |
| OS | Windows |
| 推論環境 | LM Studio 0.4.32 (Build 3) |
| API | http://localhost:1234/v1 |
| モデルID | gpt-oss-20b |
| reasoning_effort | low（APIで指定。内部適用は未検証） |
| GEPA | 0.1.4（既存仮想環境で確認） |
| Python | バージョン情報を取得して記録する |
| 008のHTTPクライアント | Python標準ライブラリ（openai不要） |

## ローカル環境の確認

既存のvenvを利用する場合は、環境を変更する前にバージョンとインタープリターを確認する。

```powershell
python --version
python -c "import sys; print(sys.executable)"
python -m pip show gepa
```

必要な場合だけ新しいプロジェクト専用環境を作る。既存の実験再現用venvを上書きしない。

```powershell
python -m venv .venv
$labPython = ".\.venv\Scripts\python.exe"
& $labPython -m pip install "gepa==0.1.4"
& $labPython -c "from gepa.optimize_anything import GEPAConfig, EngineConfig, ReflectionConfig; print('IMPORT OK')"
```

上のインストール手順は新規環境向け。既存の仮想環境を使うなら $labPython をその Python 実行ファイルに変更する。実験によっては別の依存関係が必要になる。

## ローカルAPIの接続確認

LM Studioでモデルをロードしてローカルサーバーを起動し、以下を実行。

```powershell
Invoke-RestMethod http://localhost:1234/v1/models | ConvertTo-Json -Depth 10
```

モデルIDを実際の表示と照合する。Reasoning BudgetのUI操作とAPIの reasoning_effort は混同しない。実験ごとの設定を結果に保存する。ローカルAPIを外部公開する必要はない。

## ライブ実験

実行コマンド、必要な依存関係、モデルID、出力先の注意点は [実験の実行手順](experiments/README.md) を参照する。008のライブ実行にはGEPA 0.1.4を用いる。

## 再現性

実験ごとにコミット、Pythonバージョン、依存関係、モデル名・量子化・推論設定（取得できる範囲）、ケース、seed、予算、所要時間、出力と評価を記録。公開リポジトリには認証情報、個別端末パス、秘密データを含めない。生ログや大きなデータは公開可否と利用条件を確認してから格納する。

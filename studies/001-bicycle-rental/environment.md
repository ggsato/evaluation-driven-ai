# Environment and Reproduction

> 旧Adaptive Intelligenceから引き継いだ先行実験の環境記録。新リポジトリの依存環境はまだ確定していない。

2026-12-21時点の初期探索環境。既存の実験は別のローカル作業領域で実行された。まだ本リポジトリに移行・再現確認されていないため、以下は記録と移行時の手順案である。

## 確認できている構成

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

## Experiment 008 の移行時確認

GEPA 0.1.4では設定クラスを gepa.optimize_anything からインポートする。新しい版の内部モジュール gepa.gepa_launcher は存在しない場合がある。実際に実行した版のスクリプトを保存し、自己テストと本実行を区別して記録する。

```powershell
& $labPython experiment008.py --self-test
& $labPython experiment008.py
```

上記はローカルに同ファイルが存在するディレクトリで実行する。このリポジトリ内の実行パスは移行後に確定する。

## 再現性

実験ごとにコミット、Pythonバージョン、依存関係、モデル名・量子化・推論設定（取得できる範囲）、ケース、seed、予算、所要時間、出力と評価を記録。公開リポジトリには認証情報、個別端末パス、秘密データを含めない。生ログや大きなデータは公開可否と利用条件を確認してから格納する。

# Run Study 001 experiments

## Offline: no model required

Run these from the repository root using Python 3.10 or later.

```bash
python studies/001-bicycle-rental/experiments/evaluate.py demo
python studies/001-bicycle-rental/experiments/evaluate.py replay
python studies/001-bicycle-rental/experiments/experiment007.py --self-test
python studies/001-bicycle-rental/experiments/experiment008.py --self-test
python -m unittest discover -s studies/001-bicycle-rental/tests -v
```

- `demo`: 三つの仮説が同じ観測実績を再現し、配置台数を変えたとき異なる貸出見込みになることを確認する。
- `score --case T01 --input FILE`: 自分で用意した仮説JSONを厳密評価する。他の人工市場IDは `score --help` で確認できる。
- `replay`: 原本8ファイルのハッシュ、および実験007の2回、008の52件のAI評価・4件の数理基準評価と最終集計を照合する。
- `--self-test`: 当時の評価器自身のテスト。ライブのモデル呼び出しは行わない。

新しく追加した `evaluate.py` は当時の007・008の評価関数を呼び出すオフライン実行用コード。先行実験のPythonファイルは変更していない。

## Live experiments

ローカルのOpenAI互換APIを利用する。先行研究の環境は [environment.md](../environment.md) を参照する。

### 1. 準備（Windows PowerShell）

LM Studioでモデルをロードしてローカルサーバーを起動する。

```powershell
Invoke-RestMethod http://localhost:1234/v1/models | ConvertTo-Json -Depth 10
python --version
```

先行実験のモデルはgpt-oss-20b。005/006には `openai/gpt-oss-20b`、007/008の既定値には `gpt-oss-20b` が指定されている。実際のAPIで利用可能なIDを確認する。005/006の設定は原本の定数に固定されているため、異なるモデルIDが必要なら原本を変更せずローカルのコピーを使う。007/008はCLIの `--model` と `--base-url` で指定できる。

007/008のオフライン実行および005〜007のライブ実行はPython標準ライブラリのみ。008のライブ実行に限りGEPAが必要。

### 2. Experiment 005 / 006 — 仮説生成

両方とも `experiment005_result.json` に書き込む仕様である。互いの結果や保存済み原本を上書きしないよう、新しいローカル実行ディレクトリを分ける。PowerShellでリポジトリのルートから実行する。

```powershell
$root = (Get-Location).Path
$stamp = Get-Date -Format "yyyyMMdd_HHmmss_fff"
foreach ($id in @("005", "006")) {
    $run = Join-Path $root "local_runs/$id/$stamp"
    New-Item -ItemType Directory -Path $run -ErrorAction Stop | Out-Null
    Push-Location $run
    try {
        python "$root/studies/001-bicycle-rental/experiments/experiment$id.py"
        if ($LASTEXITCODE -ne 0) { throw "Experiment $id failed" }
    } finally {
        Pop-Location
    }
}
```

各ディレクトリに独立して結果が保存される。006のファイル名・内部実験番号が005のままなのは歴史的な仕様であり、移行時に変更していない。

### 3. Experiment 007 — AIへの評価フィードバック

```powershell
$root = (Get-Location).Path
$run = Join-Path $root ("local_runs/007/" + (Get-Date -Format "yyyyMMdd_HHmmss_fff"))
New-Item -ItemType Directory -Path $run -ErrorAction Stop | Out-Null
Push-Location $run
try {
    python "$root/studies/001-bicycle-rental/experiments/experiment007.py" --model gpt-oss-20b
    if ($LASTEXITCODE -ne 0) { throw "Experiment 007 failed" }
} finally {
    Pop-Location
}
```

初回はAIが仮説を生成し、Pythonで評価する。その評価をAIに返し、2回目の仮説生成を行う。結果JSONには各回のリクエスト・レスポンス・評価が保存される。

### 4. Experiment 008 — GEPAによる指示の改善

専用仮想環境を利用する場合はリポジトリのルートで次を実行する。既存の実験環境がある場合は無断で上書きせず、その環境のPythonを使用してよい。

```powershell
python -m venv .venv
$labPython = ".\.venv\Scripts\python.exe"
& $labPython -m pip install -r studies/001-bicycle-rental/experiments/requirements-live008.txt
& $labPython studies/001-bicycle-rental/experiments/experiment008.py --self-test
& $labPython studies/001-bicycle-rental/experiments/experiment008.py --budget 32 --repeats 2 --model gpt-oss-20b
```

結果JSONは008のスクリプトと同じフォルダに日時付きで保存される（Gitでは無視される）。当時の実行は約30分を要した。予算はGEPAのmetric call budgetで、実際の呼び出し回数は予算を超えることがあり、最終評価・反省の呼び出しは別途発生する。

ライブでの推論は今回再実行していない。モデル・推論設定・実行環境や確率的挙動により出力は変わり得る。保存された結果と同一のスコアになる保証はない。

## Recorded results

保存済みソースと結果は [results/prior](../results/prior/) のmanifestで追跡する。実際の研究結果は [M0報告書](../reports/M0_findings.md)、[008の分析](008_findings.md) を参照。

新規実験は実験009以降の研究計画を合意してから追加する。

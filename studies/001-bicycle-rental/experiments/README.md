# Study 001 — 実験の案内

[012 — 行動の価値を測る](012_plan.md)：M2の数理基準。事業と観測を一つの行動として、時間順に比較する。AI不要、正式比較・再現確認済み。[研究報告書](../reports/M2_experiment012.md)。

## M0・M1：AIによる仮説生成と評価

[010 — 回答の中断と追加観測の反映の診断](010_plan.md)：009の出力上限を8192トークンに増やした再比較、C03の回答への再質問と固定入力比較。[010の比較結果](../reports/M1_experiment010.md) を参照。

[011 — 知識の更新と根拠を同時に回答](011_plan.md)：010の固定観測・前回回答を用い、取得した情報と範囲の変化を数理的に検証する。[011の比較結果](../reports/M1_experiment011.md) を参照。

**新しい実験：** [009 — 追加観測によって何が分かるか](009_plan.md)。仮説生成に加え、未知の範囲を正しく示し、追加観測で見直せるかを評価する。数理基準とAIの比較は実行済み。[比較結果](../reports/M1_experiment009.md) を参照。以下は005〜008の仮説生成能力の実験。

[Study 001の問い・人工データ・モデル](../README.md) を理解していれば、このページの実験を単独で実行できます。追加資料や旧プロジェクトは不要です。

## 何を知りたいのか

貸出実績から複数の需要仮説を考える作業を、生成AIはどの程度正確にできるでしょうか。評価結果をAIに返したり、評価によって指示を改善したりすると、その能力は向上するでしょうか。

ここで評価するのは「提示した仮説が観測実績と矛盾しないか」「追加配置の見込みが異なる仮説を提示できるか」です。真の需要を当てる実験ではありません。

## 実験の構成と結果

| 実験 | 方法 | 確認した結果 |
| --- | --- | --- |
| 005 | AIに自然言語で仮説・追加観測・経営判断を考えさせる | 観測需要と潜在需要の混同・説明の矛盾が残った |
| 006 | 数値を含む異なる需要仮説をAIに要求する | 日数の合計や観測との不一致、同じ分布の重複が生じた |
| 007 | AIにJSON形式で仮説を生成させ、数理評価の結果を返して再生成させる | 初回1.000 → 再生成0.333（一回の比較） |
| 008 | GEPAで仮説生成の指示を改善し、別の人工市場で比較する | 厳密スコアの平均は初期0.75、改善後1.00、数理的基準手法1.00 |

005〜007のプロンプトには複数地点の背景設定が含まれますが、007と008の数理評価は一つの貸出場所の需要分布を対象とします。008では学習・選択・最終評価に異なる人工ケースを使います。

### 固定の評価基準（007・008）

自由な仮説探索とは異なり、AIの出力を比較するため、決められた個数・形式で仮説を生成する課題を与えます。基本デモのT01では3件です。3件は少数の候補を比較するための固定条件であり、3件が市場を説明するのに最適という意味ではありません。008には有効な候補が2件以下しかないケースもあります。

008の固定評価器は次を確認します。

- 人数・日数が有効な整数：数理計算できる回答か。
- 日数の合計が観測日数に一致：全観測期間を表せているか。
- 貸出分布が観測データを再現：事実と矛盾しないか。
- 追加配置後の貸出見込みが異なる：判断に関係する複数の候補を示せているか。

008では指定個数に一致した場合、有効で異なる貸出見込みの数を指定個数で割ってスコアとします。個数が違えば0点です。007のスコアは異なる有効な需要分布の個数を使い、貸出見込みの種類数は別に記録します。文章の説得力や原因の正しさ、需要の真値、調査費用、事業価値は採点しません。それらは別の証拠と評価が必要です。

008の記録を分析すると、初期出力の数値文字列を整数に変換した場合も平均1.00になります。したがって今回のスコア改善だけでは、仮説生成能力そのものが向上したとは結論できません。また、基準手法も1.00です。

[詳しい分析](008_findings.md) · [研究報告書](../reports/M0_findings.md)

## オフライン実行（AI不要）

Python 3.10以上。リポジトリのルートから実行します。

```bash
python studies/001-bicycle-rental/experiments/evaluate.py score --case T01 --input studies/001-bicycle-rental/experiments/examples/hypotheses.json
python studies/001-bicycle-rental/experiments/evaluate.py replay
python studies/001-bicycle-rental/experiments/experiment007.py --self-test
python studies/001-bicycle-rental/experiments/experiment008.py --self-test
python -m unittest discover -s studies/001-bicycle-rental/tests -v
```

- `score`：仮説のJSONを固定課題の回答として採点する。自由な個数の仮説を検討する場合は `analyze` を使う。
- `replay`：007・008を実施した際のAIの回答と、その回答に対する評価結果を保存したJSONを読み、同じ評価が得られるかを再計算する。新しい推論は実行しない。原本8ファイルのハッシュ、007の2回、008の52件のAI評価・4件の数理基準評価と最終集計を照合する。
- `--self-test`：固定評価器のテスト。

## Live experiments

ローカルのOpenAI互換APIを利用する。実験環境は [environment.md](../environment.md) を参照する。

### 1. 準備（Windows PowerShell）

LM Studioでモデルをロードしてローカルサーバーを起動する。

```powershell
Invoke-RestMethod http://localhost:1234/v1/models | ConvertTo-Json -Depth 10
python --version
```

実験で使用したモデルはgpt-oss-20b。005/006には `openai/gpt-oss-20b`、007/008の既定値には `gpt-oss-20b` が指定されている。実際のAPIで利用可能なIDを確認する。005/006の設定は原本の定数に固定されているため、異なるモデルIDが必要なら原本を変更せずローカルのコピーを使う。007/008はCLIの `--model` と `--base-url` で指定できる。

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

## Experiment 013-P1 — V0事業構造モデル

[実験条件](013_plan.md) と [固定記録](013/freeze.json)。V0の原本、検算・独立AI評価、報告書を保全する。リポジトリのルートで次を実行すると、固定ファイル照合・形式参照・公開人工ケースを再検査できる。

```bash
python studies/001-bicycle-rental/experiments/check013.py
```

現実の証拠評価や事業価値の検証を実行するコマンドではない。V0を再生成しない。

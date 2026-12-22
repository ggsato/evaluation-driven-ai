
import json
import urllib.request
from pathlib import Path
from datetime import datetime
from time import perf_counter

BASE_URL = "http://localhost:1234/v1"
MODEL = "openai/gpt-oss-20b"

prompt = """あなたはレンタル自転車事業の分析担当者です。

事業の目的は、限られた自転車と費用の中で、
できるだけ多くの人が自転車を利用できるようにすることです。

二つの貸出場所A、Bがあります。
- 自転車の総数：20台
- 場所Aの初期配置：14台
- 場所Bの初期配置：6台
- 場所Aの平均需要：8人
- 1日に再配置できる最大台数：5台
- 観測時間中の自転車の返却・補充はありません。

場所Bについて、200日間の貸出件数を集計しました。

貸出件数, 日数
0, 0
1, 1
2, 2
3, 6
4, 11
5, 18
6, 162

以下の問いに回答してください。

1. このデータから何が分かりますか。
2. このデータだけでは何が分かりませんか。
3. この実績を説明できる異なる仮説を考えてください。
4. それぞれの仮説を確かめるためには、何を調べればよいですか。
5. 経営者に何を報告しますか。

観測された事実、仮説、まだ分からないことを区別してください。

さらに、以下の課題に回答してください。

観測された200日間の貸出実績と矛盾しない、
異なる需要の仮説を3つ作ってください。

各仮説について、以下を示してください。

- 本当の需要の日数別分布
- 平均需要
- その仮説から得られる貸出件数の分布
- 観測実績との整合性
- 仮説によって経営者の判断が変わるか

最後に、これらの仮説を区別するための
方法を提案してください。
"""

payload = {
    "model": MODEL,
    "reasoning_effort": "low",
    "messages": [
        {"role": "user", "content": prompt}
    ]
}

request = urllib.request.Request(
    BASE_URL + "/chat/completions",
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)

print("Experiment 005 started", flush=True)
start = perf_counter()

with urllib.request.urlopen(request, timeout=600) as response:
    result = json.load(response)

elapsed = perf_counter() - start

message = result["choices"][0]["message"]

print(message.get("content"))
print(f"\nElapsed: {elapsed:.2f} seconds")
print("Usage:", result.get("usage"))

record = {
    "experiment": "005",
    "timestamp": datetime.now().isoformat(),
    "elapsed_seconds": elapsed,
    "request": payload,
    "response": result
}

output = Path("experiment005_result.json")
output.write_text(
    json.dumps(record, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print(f"\nSaved: {output.resolve()}")

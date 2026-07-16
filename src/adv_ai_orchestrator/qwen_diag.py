import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

qwen = ChatOpenAI(
    base_url=os.environ["QWEN_BASE_URL"],
    model=os.environ["QWEN_MODEL"],
    api_key="local-no-key",
    max_tokens=8192,  # 持ち時間を倍に
)

spec_json = Path("out/tasks/ADV-AUDIO-002/spec.json").read_text(encoding="utf-8")
resp = qwen.invoke(
    "あなたはUnity ADVゲーム開発チームの実装担当エンジニアです。\n"
    "以下の作業指示書を読み、実装設計案を日本語で書いてください。\n"
    "含めるもの: 作成するクラスと責務 / 主要メソッドのシグネチャ / テスト方針。\n"
    "存在が不確かなAPIは「要確認」と明記すること。\n\n"
    f"作業指示書:\n{spec_json}"
)

# 診断情報を表示
meta = resp.response_metadata
print(f"finish_reason: {meta.get('finish_reason')}")
print(f"token_usage : {meta.get('token_usage')}")
print(f"contentの長さ: {len(resp.content or '')}文字")

out = resp.content or "(contentが空でした)"
Path("out/tasks/ADV-AUDIO-002/worker_plan.md").write_text(out, encoding="utf-8")
print("---本編の先頭300文字---")
print(out[:300])

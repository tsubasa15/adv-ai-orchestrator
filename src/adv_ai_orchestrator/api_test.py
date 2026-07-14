import os
from dotenv import load_dotenv
from anthropic import Anthropic

# .envからAPIキーを読み込む
load_dotenv()

# クライアント作成(ANTHROPIC_API_KEYを自動で使ってくれる)
client = Anthropic()
model = os.environ["CLAUDE_LEAD_MODEL"]

# Claudeに1回だけ話しかける
resp = client.messages.create(
    model=model,
    max_tokens=256,
    messages=[{"role": "user",
               "content": "接続テストです。日本語で一言返答してください。"}],
)

print(f"モデル: {resp.model}")
print(f"入力トークン: {resp.usage.input_tokens}")
print(f"出力トークン: {resp.usage.output_tokens}")
print(f"返答: {resp.content[0].text}")

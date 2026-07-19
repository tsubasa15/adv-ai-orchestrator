"""DeepSeek V4 接続テスト(OpenAI互換なのでChatOpenAIを流用)"""
import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

deepseek = ChatOpenAI(
    base_url=os.environ["DEEPSEEK_BASE_URL"],
    model=os.environ["DEEPSEEK_MODEL"],
    api_key=os.environ["DEEPSEEK_API_KEY"],
    max_tokens=512,
)

resp = deepseek.invoke(
    "接続テストです。ゲーム開発チームの補佐エンジニアとして日本語で一言挨拶を。"
)
print(resp.content)

usage = getattr(resp, "usage_metadata", None)
if usage:
    print(f"(入力 {usage['input_tokens']} / 出力 {usage['output_tokens']} トークン)")

import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

senior = ChatGoogleGenerativeAI(
    model=os.environ["GEMINI_SENIOR_MODEL"],
    max_output_tokens=1024,
)

def extract_text(content) -> str:
    """Geminiの応答(文字列 or 部品リスト)から本文テキストだけを取り出す"""
    if isinstance(content, str):
        return content
    return "".join(
        part.get("text", "") for part in content if isinstance(part, dict)
    )

resp = senior.invoke("接続テストです。ゲーム開発チームのシニアエンジニアとして日本語で一言挨拶を。")
print(extract_text(resp.content))

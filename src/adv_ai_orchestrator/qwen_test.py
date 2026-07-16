import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

# ローカルQwenサーバーへの接続(APIキーは形式上必要なだけなのでダミー)
qwen = ChatOpenAI(
    base_url=os.environ["QWEN_BASE_URL"],
    model=os.environ["QWEN_MODEL"],
    api_key="local-no-key",
    max_tokens=1024,
)

resp = qwen.invoke("UnityでシングルトンパターンのGameManagerを書く時の注意点を、日本語で3つだけ簡潔に。")
print(resp.content)

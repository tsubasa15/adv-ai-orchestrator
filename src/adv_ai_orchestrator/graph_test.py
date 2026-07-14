import os
from typing import TypedDict
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph, START, END

load_dotenv()

# --- State: コンベアの上を流れる「伝票」の項目定義 ---
class TaskState(TypedDict):
    objective: str       # 人間が入力する要件
    lead_response: str   # Claude Leadが書き込む返答

# --- Claude Lead ノード(作業員その1) ---
llm = ChatAnthropic(model=os.environ["CLAUDE_LEAD_MODEL"], max_tokens=512)

def claude_lead(state: TaskState) -> dict:
    prompt = (
        "あなたはADVゲーム開発チームのリードエンジニアです。\n"
        "次の要件を受け取ったら、確認すべき点を3つだけ日本語で挙げてください。\n\n"
        f"要件: {state['objective']}"
    )
    resp = llm.invoke(prompt)
    # 伝票に自分の担当欄だけ書き込んで返す
    return {"lead_response": resp.content}

# --- コンベアの組み立て: START → claude_lead → END ---
builder = StateGraph(TaskState)
builder.add_node("claude_lead", claude_lead)
builder.add_edge(START, "claude_lead")
builder.add_edge("claude_lead", END)
graph = builder.compile()

# --- 伝票を1枚流してみる ---
result = graph.invoke({
    "objective": "NaninovelのSFX再生をCRIWAREに差し替えたい",
    "lead_response": "",
})

print("=== Claude Leadの返答 ===")
print(result["lead_response"])

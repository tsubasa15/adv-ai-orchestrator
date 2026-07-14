import os
import json
from typing import TypedDict
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph, START, END

load_dotenv()

PRICE_IN_USD = 3.00 / 1_000_000
PRICE_OUT_USD = 15.00 / 1_000_000

# --- 作業指示書のフォーマット(前回と同じ) ---
class TaskSpec(BaseModel):
    task_id: str = Field(description="ADV-AUDIO-001 のような形式のタスクID")
    objective: str = Field(description="このタスクで実現すること(1〜2文)")
    allowed_paths: list[str] = Field(description="変更を許可するパスのリスト")
    forbidden_paths: list[str] = Field(
        description="変更禁止パス。必ず Assets/Vendor/** を含める")
    acceptance_criteria: list[str] = Field(
        description="機械的に判定できる受け入れ条件のリスト")
    max_attempts: int = Field(description="最大試行回数(通常3)")

# --- 伝票(State): 構想メモの項目に近づけた版 ---
class TaskState(TypedDict):
    requirement: str       # 人間が入力する要件
    spec: dict             # Leadが作成する作業指示書
    total_cost_usd: float  # このタスクで使った累積コスト
    status: str            # 今どの工程まで進んだか

# --- Claude Lead ノード ---
llm = ChatAnthropic(model=os.environ["CLAUDE_LEAD_MODEL"], max_tokens=1024)
lead_llm = llm.with_structured_output(TaskSpec, include_raw=True)

def claude_lead(state: TaskState) -> dict:
    result = lead_llm.invoke(
        "あなたはADVゲーム開発チームのリードエンジニアです。\n"
        "次の要件を、ローカルの実装担当AIに渡す作業指示書にしてください。\n\n"
        f"要件: {state['requirement']}"
    )
    usage = result["raw"].usage_metadata
    cost = (usage["input_tokens"] * PRICE_IN_USD
            + usage["output_tokens"] * PRICE_OUT_USD)
    # 伝票の自分の担当欄に書き込み、コストを足し込む
    return {
        "spec": result["parsed"].model_dump(),
        "total_cost_usd": state["total_cost_usd"] + cost,
        "status": "spec_created",
    }

# --- コンベア組み立て(まだLead1人だけ) ---
builder = StateGraph(TaskState)
builder.add_node("claude_lead", claude_lead)
builder.add_edge(START, "claude_lead")
builder.add_edge("claude_lead", END)
graph = builder.compile()

# --- 伝票を1枚流す ---
result = graph.invoke({
    "requirement": "NaninovelのSFX再生をCRIWAREに差し替えたい",
    "spec": {},
    "total_cost_usd": 0.0,
    "status": "new",
})

print(f"status: {result['status']}")
print(f"累積コスト: ${result['total_cost_usd']:.6f}")
print("\n=== 作業指示書 ===")
print(json.dumps(result["spec"], ensure_ascii=False, indent=2))

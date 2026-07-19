import os
import sys
import json
from pathlib import Path
from typing import TypedDict
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph, START, END

load_dotenv()

PRICE_IN_USD = 3.00 / 1_000_000
PRICE_OUT_USD = 15.00 / 1_000_000

VISION = Path("docs/vision.md").read_text(encoding="utf-8")
SYSTEM_PROMPT = (
    "あなたはADVゲーム開発チームのリードエンジニアです。\n"
    "以下の構想ドキュメントの規約に必ず従って作業指示書を作成してください。\n\n"
    "---\n\n" + VISION
)

class TaskSpec(BaseModel):
    task_id: str = Field(description="ADV-AUDIO-001 のような形式のタスクID")
    objective: str = Field(description="このタスクで実現すること(1〜2文)")
    allowed_paths: list[str] = Field(description="変更を許可するパスのリスト")
    forbidden_paths: list[str] = Field(description="変更禁止パスのリスト")
    acceptance_criteria: list[str] = Field(
        description="機械的に判定できる受け入れ条件のリスト")
    max_attempts: int = Field(description="最大試行回数(通常3)")

class TaskState(TypedDict):
    requirement: str
    spec: dict
    total_cost_usd: float
    status: str

llm = ChatAnthropic(model=os.environ["CLAUDE_LEAD_MODEL"], max_tokens=4096)
lead_llm = llm.with_structured_output(TaskSpec, include_raw=True)

def claude_lead(state: TaskState) -> dict:
    result = lead_llm.invoke([
        ("system", SYSTEM_PROMPT),
        ("user", f"次の要件を作業指示書にしてください。\n\n要件: {state['requirement']}"),
    ])
    usage = result["raw"].usage_metadata
    cost = (usage["input_tokens"] * PRICE_IN_USD
            + usage["output_tokens"] * PRICE_OUT_USD)
    return {
        "spec": result["parsed"].model_dump(),
        "total_cost_usd": state["total_cost_usd"] + cost,
        "status": "spec_created",
    }

builder = StateGraph(TaskState)
builder.add_node("claude_lead", claude_lead)
builder.add_edge(START, "claude_lead")
builder.add_edge("claude_lead", END)
graph = builder.compile()

# コマンドの後ろに書いた文章を要件として受け取る
requirement = " ".join(sys.argv[1:])
if not requirement:
    print("使い方: uv run python src/adv_ai_orchestrator/run_lead.py 要件の文章")
    sys.exit(1)

result = graph.invoke({
    "requirement": requirement,
    "spec": {},
    "total_cost_usd": 0.0,
    "status": "new",
})

# 指示書はファイルへ保存し、画面には要約だけ出す
out_dir = Path("out/specs")
out_dir.mkdir(parents=True, exist_ok=True)
out_path = out_dir / f"{result['spec']['task_id']}.json"
out_path.write_text(
    json.dumps(result["spec"], ensure_ascii=False, indent=2), encoding="utf-8")

print(f"status : {result['status']}")
print(f"コスト : ${result['total_cost_usd']:.6f}")
print(f"保存先 : {out_path}")
print(f"開くには: open -e {out_path}")

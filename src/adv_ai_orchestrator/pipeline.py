import os
import sys
import json
import subprocess
from pathlib import Path
from typing import TypedDict
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI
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
    requirement: str       # 人間の要件
    spec: dict             # Leadの作業指示書
    worker_output: str     # Qwenの実装案
    check_passed: bool     # 検品結果
    check_report: str      # 検品の生レポート
    total_cost_usd: float  # クラウドAPIの累積コスト
    status: str

lead_llm = ChatAnthropic(
    model=os.environ["CLAUDE_LEAD_MODEL"], max_tokens=1024
).with_structured_output(TaskSpec, include_raw=True)

qwen_llm = ChatOpenAI(
    base_url=os.environ["QWEN_BASE_URL"],
    model=os.environ["QWEN_MODEL"],
    api_key="local-no-key",
    max_tokens=8192,
)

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

def qwen_worker(state: TaskState) -> dict:
    spec_json = json.dumps(state["spec"], ensure_ascii=False, indent=2)
    resp = qwen_llm.invoke(
        "あなたはUnity ADVゲーム開発チームの実装担当エンジニアです。\n"
        "以下の作業指示書を読み、実装設計案を日本語で書いてください。\n"
        "含めるもの: 作成するクラスと責務 / 主要メソッドのシグネチャ / テスト方針。\n"
        "allowed_paths の外のファイルには一切触れない前提で書くこと。\n"
        "存在が不確かなAPIは「要確認」と明記すること。\n\n"
        f"作業指示書:\n{spec_json}"
    )
    return {"worker_output": resp.content, "status": "worker_done"}

def unity_check(state: TaskState) -> dict:
    result = subprocess.run(
        ["ssh", os.environ["WIN_SSH_TARGET"], os.environ["WIN_CHECK_COMMAND"]],
        capture_output=True, text=True, timeout=1800,
    )
    passed = result.returncode == 0
    return {
        "check_passed": passed,
        "check_report": result.stdout,
        "status": "check_passed" if passed else "check_failed",
    }

builder = StateGraph(TaskState)
builder.add_node("claude_lead", claude_lead)
builder.add_node("qwen_worker", qwen_worker)
builder.add_node("unity_check", unity_check)
builder.add_edge(START, "claude_lead")
builder.add_edge("claude_lead", "qwen_worker")
builder.add_edge("qwen_worker", "unity_check")
builder.add_edge("unity_check", END)
graph = builder.compile()

requirement = " ".join(sys.argv[1:])
if not requirement:
    print("使い方: uv run python src/adv_ai_orchestrator/pipeline.py 要件の文章")
    sys.exit(1)

result = graph.invoke({
    "requirement": requirement,
    "spec": {},
    "worker_output": "",
    "check_passed": False,
    "check_report": "",
    "total_cost_usd": 0.0,
    "status": "new",
})

task_dir = Path("out/tasks") / result["spec"]["task_id"]
task_dir.mkdir(parents=True, exist_ok=True)
(task_dir / "spec.json").write_text(
    json.dumps(result["spec"], ensure_ascii=False, indent=2), encoding="utf-8")
(task_dir / "worker_plan.md").write_text(result["worker_output"], encoding="utf-8")
(task_dir / "check_report.txt").write_text(result["check_report"], encoding="utf-8")

print(f"status : {result['status']}")
print(f"検品   : {'合格' if result['check_passed'] else '不合格'}")
print(f"クラウドコスト: ${result['total_cost_usd']:.6f}")
print(f"保存先 : {task_dir}/")

lead_llm = ChatAnthropic(
    model=os.environ["CLAUDE_LEAD_MODEL"], max_tokens=1024
).with_structured_output(TaskSpec, include_raw=True)

qwen_llm = ChatOpenAI(
    base_url=os.environ["QWEN_BASE_URL"],
    model=os.environ["QWEN_MODEL"],
    api_key="local-no-key",
    max_tokens=8192,
)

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

def qwen_worker(state: TaskState) -> dict:
    spec_json = json.dumps(state["spec"], ensure_ascii=False, indent=2)
    resp = qwen_llm.invoke(
        "あなたはUnity ADVゲーム開発チームの実装担当エンジニアです。\n"
        "以下の作業指示書を読み、実装設計案を日本語で書いてください。\n"
        "含めるもの: 作成するクラスと責務 / 主要メソッドのシグネチャ / テスト方針。\n"
        "allowed_paths の外のファイルには一切触れない前提で書くこと。\n"
        "存在が不確かなAPIは「要確認」と明記すること。\n\n"
        f"作業指示書:\n{spec_json}"
    )
    return {"worker_output": resp.content, "status": "worker_done"}

def unity_check(state: TaskState) -> dict:
    result = subprocess.run(
        ["ssh", os.environ["WIN_SSH_TARGET"], os.environ["WIN_CHECK_COMMAND"]],
        capture_output=True, text=True, timeout=1800,
    )
    passed = result.returncode == 0
    return {
        "check_passed": passed,
        "check_report": result.stdout,
        "status": "check_passed" if passed else "check_failed",
    }

builder = StateGraph(TaskState)
builder.add_node("claude_lead", claude_lead)
builder.add_node("qwen_worker", qwen_worker)
builder.add_node("unity_check", unity_check)
builder.add_edge(START, "claude_lead")
builder.add_edge("claude_lead", "qwen_worker")
builder.add_edge("qwen_worker", "unity_check")
builder.add_edge("unity_check", END)
graph = builder.compile()

requirement = " ".join(sys.argv[1:])
if not requirement:
    print("使い方: uv run python src/adv_ai_orchestrator/pipeline.py 要件の文章")
    sys.exit(1)

result = graph.invoke({
    "requirement": requirement,
    "spec": {},
    "worker_output": "",
    "check_passed": False,
    "check_report": "",
    "total_cost_usd": 0.0,
    "status": "new",
})

task_dir = Path("out/tasks") / result["spec"]["task_id"]
task_dir.mkdir(parents=True, exist_ok=True)
(task_dir / "spec.json").write_text(
    json.dumps(result["spec"], ensure_ascii=False, indent=2), encoding="utf-8")
(task_dir / "worker_plan.md").write_text(result["worker_output"], encoding="utf-8")
(task_dir / "check_report.txt").write_text(result["check_report"], encoding="utf-8")

print(f"status : {result['status']}")
print(f"検品   : {'合格' if result['check_passed'] else '不合格'}")
print(f"クラウドコスト: ${result['total_cost_usd']:.6f}")
print(f"保存先 : {task_dir}/")

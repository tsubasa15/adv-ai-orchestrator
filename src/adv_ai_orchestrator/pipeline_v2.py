"""ADV開発AIパイプライン v2: Lead → Worker → 検品 → シニア(差し戻しループ付き)

差し戻しは2方向:
  実装が悪い → Qwen Workerへ(指摘を同封して書き直し)
  仕様が悪い → Claude Leadへ(指示書を改訂)
上限 MAX_ATTEMPTS 回で打ち切り、人間の判断へエスカレーション。
"""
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
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, START, END

load_dotenv()

PRICE_IN_USD = 3.00 / 1_000_000
PRICE_OUT_USD = 15.00 / 1_000_000
MAX_ATTEMPTS = 3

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
    worker_output: str     # Qwenの実装案(最新版)
    review_text: str       # シニアの講評(最新版)
    review_approved: bool  # シニアの承認可否
    check_passed: bool     # 機械検品の結果
    check_report: str      # 検品の生レポート
    attempt_count: int     # Qwenの挑戦回数
    total_cost_usd: float  # クラウドAPIの累積コスト
    status: str

def extract_text(content) -> str:
    """Geminiの応答(文字列 or 部品リスト)から本文だけを取り出す"""
    if isinstance(content, str):
        return content
    return "".join(
        part.get("text", "") for part in content if isinstance(part, dict)
    )

# ===== モデル(3社連合) =====
lead_llm = ChatAnthropic(
    model=os.environ["CLAUDE_LEAD_MODEL"], max_tokens=1024
).with_structured_output(TaskSpec, include_raw=True)

qwen_llm = ChatOpenAI(
    base_url=os.environ["QWEN_BASE_URL"],
    model=os.environ["QWEN_MODEL"],
    api_key="local-no-key",
    max_tokens=8192,
)

senior_llm = ChatGoogleGenerativeAI(
    model=os.environ["GEMINI_SENIOR_MODEL"],
    max_output_tokens=4096,
)

# ===== ノード =====
def claude_lead(state: TaskState) -> dict:
    print(">> Lead: 指示書を作成中...", flush=True)
    user_msg = f"次の要件を作業指示書にしてください。\n\n要件: {state['requirement']}"
    if state["review_text"] and state["status"] == "review_rejected_spec":
        user_msg = (
            "あなたが以前作成した作業指示書に、実行不可能または矛盾した受け入れ条件が"
            "含まれているとシニアから指摘されました。指摘をすべて解消した改訂版を作成してください。\n\n"
            f"【元の指示書】\n{json.dumps(state['spec'], ensure_ascii=False, indent=2)}\n\n"
            f"【シニアの指摘】\n{state['review_text']}\n\n"
            f"【元の要件】{state['requirement']}"
        )
    result = lead_llm.invoke([
        ("system", SYSTEM_PROMPT),
        ("user", user_msg),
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
    print(f">> Qwen: 設計案を執筆中(挑戦{state['attempt_count'] + 1}回目)...", flush=True)
    spec_json = json.dumps(state["spec"], ensure_ascii=False, indent=2)
    feedback = ""
    if state["review_text"]:  # 差し戻しからの再挑戦なら指摘を同封
        feedback = (
            "\n\n【前回の設計案へのシニアレビュー(差し戻し理由)】\n"
            "以下の指摘をすべて解消した改訂版を書いてください:\n"
            f"{state['review_text']}\n\n"
            f"【前回のあなたの設計案】\n{state['worker_output']}"
        )
    resp = qwen_llm.invoke(
        "あなたはUnity ADVゲーム開発チームの実装担当エンジニアです。\n"
        "以下の作業指示書を読み、実装設計案を日本語で書いてください。\n"
        "含めるもの: 作成するクラスと責務 / 主要メソッドのシグネチャ / テスト方針。\n"
        "allowed_paths の外のファイルには一切触れない前提で書くこと。\n"
        "存在が不確かなAPIは「要確認」と明記すること。\n\n"
        f"作業指示書:\n{spec_json}{feedback}"
    )
    return {
        "worker_output": resp.content,
        "attempt_count": state["attempt_count"] + 1,
        "status": "worker_done",
    }

CLEANUP_CMD = (
    'powershell -Command "'
    "Get-Process Unity -ErrorAction SilentlyContinue | Stop-Process -Force; "
    "Remove-Item -Force 'D:\\Projects\\Iono.V2\\Temp\\UnityLockfile' -ErrorAction SilentlyContinue"
    '"'
)

def unity_check(state: TaskState) -> dict:
    print(">> 検品: 前回の残骸を掃除中...", flush=True)
    subprocess.run(
        ["ssh", os.environ["WIN_SSH_TARGET"], CLEANUP_CMD],
        capture_output=True, text=True, timeout=120,
    )
    print(">> 検品: Windowsで実行中(数分かかります)...", flush=True)
    try:
        result = subprocess.run(
            ["ssh", os.environ["WIN_SSH_TARGET"], os.environ["WIN_CHECK_COMMAND"]],
            capture_output=True, text=True, timeout=900,
        )
    except subprocess.TimeoutExpired:
        return {
            "check_passed": False,
            "check_report": "検品が15分以内に完了しませんでした(タイムアウト)",
            "status": "check_failed",
        }
    passed = result.returncode == 0
    return {
        "check_passed": passed,
        "check_report": result.stdout,
        "status": "check_passed" if passed else "check_failed",
    }

def senior_review(state: TaskState) -> dict:
    print(">> シニア: レビュー中...", flush=True)
    spec_json = json.dumps(state["spec"], ensure_ascii=False, indent=2)
    resp = senior_llm.invoke(
        "あなたはUnity ADVゲーム開発チームのシニアエンジニアです。\n"
        "以下の作業指示書と、実装担当AIが書いた設計案をレビューしてください。\n"
        "観点: 指示書との整合 / allowed_paths外への言及 / 実在が不確かなAPIの断定 / テスト方針の妥当性。\n"
        "確信が持てない点は推測で断定せず「要確認」として分けること。\n"
        "最後に必ず次のいずれか1行で締めること:\n"
        "「判定: 承認」\n"
        "「判定: 差し戻し(実装)」…設計案側に問題がある場合\n"
        "「判定: 差し戻し(仕様)」…指示書の受け入れ条件自体が実行不可能・矛盾している場合\n\n"
        f"【何回目の提出か】{state['attempt_count']}回目\n"
        f"【機械検品の結果】{'合格' if state['check_passed'] else '不合格'}\n\n"
        f"【作業指示書】\n{spec_json}\n\n"
        f"【設計案】\n{state['worker_output']}"
    )
    review = extract_text(resp.content)
    approved = "判定: 承認" in review
    spec_fault = ("差し戻し(仕様)" in review) or ("差し戻し（仕様）" in review)
    if approved:
        status = "approved"
    elif spec_fault:
        status = "review_rejected_spec"
    else:
        status = "review_rejected_impl"
    return {
        "review_text": review,
        "review_approved": approved,
        "status": status,
    }

# ===== 配線: 2方向差し戻しループ付きコンベア =====
def after_review(state: TaskState) -> str:
    """シニアの後の審判: 承認→出口 / 仕様差し戻し→Lead / 実装差し戻し→Qwen(上限あり)"""
    if state["review_approved"]:
        return "done"
    if state["attempt_count"] >= MAX_ATTEMPTS:
        return "give_up"
    if state["status"] == "review_rejected_spec":
        return "retry_lead"
    return "retry_worker"

builder = StateGraph(TaskState)
builder.add_node("claude_lead", claude_lead)
builder.add_node("qwen_worker", qwen_worker)
builder.add_node("unity_check", unity_check)
builder.add_node("senior_review", senior_review)
builder.add_edge(START, "claude_lead")
builder.add_edge("claude_lead", "qwen_worker")
builder.add_edge("qwen_worker", "unity_check")
builder.add_edge("unity_check", "senior_review")
builder.add_conditional_edges(
    "senior_review",
    after_review,
    {
        "done": END,
        "give_up": END,
        "retry_worker": "qwen_worker",
        "retry_lead": "claude_lead",
    },
)
graph = builder.compile()

# ===== 実行部 =====
requirement = " ".join(sys.argv[1:])
if not requirement:
    print("使い方: uv run python src/adv_ai_orchestrator/pipeline_v2.py 要件の文章")
    sys.exit(1)

result = graph.invoke({
    "requirement": requirement,
    "spec": {},
    "worker_output": "",
    "review_text": "",
    "review_approved": False,
    "check_passed": False,
    "check_report": "",
    "attempt_count": 0,
    "total_cost_usd": 0.0,
    "status": "new",
})

task_dir = Path("out/tasks") / result["spec"]["task_id"]
task_dir.mkdir(parents=True, exist_ok=True)
(task_dir / "spec.json").write_text(
    json.dumps(result["spec"], ensure_ascii=False, indent=2), encoding="utf-8")
(task_dir / "worker_plan.md").write_text(result["worker_output"], encoding="utf-8")
(task_dir / "check_report.txt").write_text(result["check_report"], encoding="utf-8")
(task_dir / "senior_review.md").write_text(result["review_text"], encoding="utf-8")

final = "承認" if result["review_approved"] else f"上限{MAX_ATTEMPTS}回で打ち切り(人間の判断へ)"
print(f"status : {result['status']}")
print(f"挑戦回数: {result['attempt_count']}回")
print(f"検品   : {'合格' if result['check_passed'] else '不合格'}")
print(f"最終判定: {final}")
print(f"クラウドコスト: ${result['total_cost_usd']:.6f}")
print("--- シニア講評(抜粋) ---")
print(result["review_text"][:600])
print(f"(全文: {task_dir}/senior_review.md)")
print(f"保存先 : {task_dir}/")

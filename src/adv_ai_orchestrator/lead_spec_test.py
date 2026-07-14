import os
import json
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_anthropic import ChatAnthropic

load_dotenv()

# --- 料金表(2026年7月時点のSonnet 4.6単価。変わったらここを直す) ---
PRICE_IN_USD = 3.00 / 1_000_000   # 入力1トークンあたり
PRICE_OUT_USD = 15.00 / 1_000_000  # 出力1トークンあたり
USD_JPY = 150  # ざっくり円換算用

# --- 作業指示書(伝票)のフォーマット定義 ---
class TaskSpec(BaseModel):
    task_id: str = Field(description="ADV-AUDIO-001 のような形式のタスクID")
    objective: str = Field(description="このタスクで実現すること(1〜2文)")
    allowed_paths: list[str] = Field(description="変更を許可するパスのリスト")
    forbidden_paths: list[str] = Field(
        description="変更禁止パス。必ず Assets/Vendor/** を含める")
    acceptance_criteria: list[str] = Field(
        description="機械的に判定できる受け入れ条件のリスト")
    max_attempts: int = Field(description="最大試行回数(通常3)")

# --- Claude Leadを「TaskSpec型で必ず答えるモード」にする ---
llm = ChatAnthropic(model=os.environ["CLAUDE_LEAD_MODEL"], max_tokens=1024)
lead = llm.with_structured_output(TaskSpec, include_raw=True)

# --- 要件を渡して作業指示書を作らせる ---
requirement = "NaninovelのSFX再生をCRIWAREに差し替えたい"
result = lead.invoke(
    "あなたはADVゲーム開発チームのリードエンジニアです。\n"
    "次の要件を、ローカルの実装担当AIに渡す作業指示書にしてください。\n\n"
    f"要件: {requirement}"
)

# --- 結果表示 ---
spec: TaskSpec = result["parsed"]
print("=== 作業指示書 ===")
print(json.dumps(spec.model_dump(), ensure_ascii=False, indent=2))

# --- コスト計算 ---
usage = result["raw"].usage_metadata
cost_usd = (usage["input_tokens"] * PRICE_IN_USD
            + usage["output_tokens"] * PRICE_OUT_USD)
print("\n=== コスト ===")
print(f"入力 {usage['input_tokens']} トークン / 出力 {usage['output_tokens']} トークン")
print(f"約 ${cost_usd:.6f}(約 {cost_usd * USD_JPY:.3f} 円)")

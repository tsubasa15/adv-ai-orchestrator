"""机上タスク実行係(執筆者切替対応): 指示書+ブリーフィングを渡しレポートを書かせる

使い方:
  uv run python src/adv_ai_orchestrator/write_report.py <指示書.json> <ブリーフィング.md> [qwen|deepseek]
  (第3引数省略時は qwen)

出力: out/tasks/<task_id>/report_<執筆者>.md
"""
import sys
import os
import json
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

def make_writer(name: str) -> ChatOpenAI:
    if name == "deepseek":
        return ChatOpenAI(
            base_url=os.environ["DEEPSEEK_BASE_URL"],
            model=os.environ["DEEPSEEK_MODEL"],
            api_key=os.environ["DEEPSEEK_API_KEY"],
            max_tokens=8192,
        )
    return ChatOpenAI(
        base_url=os.environ["QWEN_BASE_URL"],
        model=os.environ["QWEN_MODEL"],
        api_key="local-no-key",
        max_tokens=8192,
    )

def main() -> None:
    if len(sys.argv) < 3:
        print("使い方: write_report.py <指示書.json> <ブリーフィング.md> [qwen|deepseek]")
        sys.exit(1)

    spec = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    briefing = Path(sys.argv[2]).read_text(encoding="utf-8")
    writer_name = sys.argv[3] if len(sys.argv) > 3 else "qwen"
    if writer_name not in ("qwen", "deepseek"):
        print("執筆者は qwen か deepseek を指定してください")
        sys.exit(1)

    task_id = spec["task_id"]
    writer = make_writer(writer_name)

    print(f"{writer_name} がレポート執筆中: {task_id}...")
    resp = writer.invoke(
        "あなたはUnity ADVゲーム開発チームの実装担当エンジニアです。\n"
        "以下の作業指示書に従い、成果物のレポート(Markdown)を書いてください。\n"
        "\n"
        "絶対のルール:\n"
        "- 根拠は添付のブリーフィング(事実資料)のみ。あなたの一般知識で断定しない\n"
        "- ブリーフィングに情報がない項目は「情報不足(要追加分析)」と正直に書く\n"
        "- 受け入れ条件のセクション構成・記載要件をすべて満たすこと\n"
        "- 出力はレポート本文のMarkdownのみ。前置きや説明は不要\n"
        "\n"
        f"【作業指示書】\n{json.dumps(spec, ensure_ascii=False, indent=2)}\n\n"
        f"【ブリーフィング(事実資料)】\n{briefing}"
    )

    out_dir = Path("out/tasks") / task_id
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"report_{writer_name}.md"
    out_path.write_text((resp.content or "") + "\n", encoding="utf-8")
    print(f"保存: {out_path}({len(resp.content or '')}文字)")

    usage = getattr(resp, "usage_metadata", None)
    if usage:
        print(f"トークン: 入力 {usage['input_tokens']} / 出力 {usage['output_tokens']}")

if __name__ == "__main__":
    main()

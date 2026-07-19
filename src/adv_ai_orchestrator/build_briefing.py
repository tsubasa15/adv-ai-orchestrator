"""ブリーフィング係(Context Builder): 分析YAML群を「事実のみ」の資料に圧縮する

タスク指示書と分析YAMLをGeminiに読ませ、Leadに渡すためのコンパクトな
事実資料(ブリーフィング)を作る。意見・推奨・設計判断は書かせない。

使い方:
  uv run python src/adv_ai_orchestrator/build_briefing.py out/specs/ADV-RES-001.json Runtime/Resource Editor/Resource
  (第1引数: 指示書JSON / 第2引数以降: 読ませる分析フォルダ)

出力: out/briefings/<task_id>.md
"""
import os
import sys
import json
from pathlib import Path

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

ANALYSIS_ROOT = Path("out/analysis")
OUT_ROOT = Path("out/briefings")
MAX_INPUT_CHARS = 400_000  # 安全弁(Gemini無料枠のレート制限対策)

def extract_text(content) -> str:
    if isinstance(content, str):
        return content
    return "".join(
        part.get("text", "") for part in content if isinstance(part, dict)
    )

def main() -> None:
    if len(sys.argv) < 3:
        print("使い方: build_briefing.py <指示書.json> <分析フォルダ> [分析フォルダ...]")
        sys.exit(1)

    spec_path = Path(sys.argv[1])
    folders = sys.argv[2:]
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    task_id = spec["task_id"]

    # 対象フォルダの分析YAMLをかき集める
    chunks = []
    count = 0
    for folder in folders:
        for y in sorted((ANALYSIS_ROOT / folder).rglob("*.yaml")):
            chunks.append(f"===== {y.relative_to(ANALYSIS_ROOT)} =====\n"
                          + y.read_text(encoding="utf-8"))
            count += 1
    material = "\n\n".join(chunks)
    print(f"収集: {count}枚のYAML({len(material):,}文字)")
    if count == 0:
        print("分析YAMLが見つかりません。フォルダ名を確認してください")
        sys.exit(1)
    if len(material) > MAX_INPUT_CHARS:
        print(f"警告: 資料が大きすぎます({len(material):,} > {MAX_INPUT_CHARS:,})。フォルダを絞ってください")
        sys.exit(1)

    gemini = ChatGoogleGenerativeAI(
        model=os.environ["GEMINI_SENIOR_MODEL"],
        max_output_tokens=8192,
    )

    prompt = (
        "あなたは開発チームの情報整理係です。リードエンジニアが下記タスクの指示書を\n"
        "詳細化・実行判断するために必要な【事実だけ】を、分析資料から抽出してください。\n"
        "\n"
        "絶対のルール:\n"
        "- 意見・推奨・設計判断・「〜すべき」「〜が良い」という表現を一切書かない\n"
        "- 分析資料に書かれていないことを書かない(あなたの一般知識で補完しない)\n"
        "- すべての事実に出典(YAMLのファイルパス)を付ける\n"
        "- タスクに無関係な事実は省く\n"
        "\n"
        "出力フォーマット(Markdown):\n"
        "# ブリーフィング: " + task_id + "\n"
        "## タスクに関係するシンボルと事実\n"
        "- <シンボル名>(<出典パス>): 責務 / 状態保持の有無 / 拡張ポイント\n"
        "## 指示書の受け入れ条件に直接関係する事実\n"
        "- <条件の要旨> → <関係する事実と出典>\n"
        "## 情報が不足している領域\n"
        "- <分析資料からは判明しないこと>(推測はしない。不足の申告のみ)\n"
        "\n"
        f"【タスク指示書】\n{json.dumps(spec, ensure_ascii=False, indent=2)}\n\n"
        f"【分析資料({count}枚)】\n{material}"
    )

    print("Geminiがブリーフィングを作成中...")
    resp = gemini.invoke(prompt)
    briefing = extract_text(resp.content)

    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    out_path = OUT_ROOT / f"{task_id}.md"
    out_path.write_text(briefing + "\n", encoding="utf-8")
    print(f"保存: {out_path}({len(briefing):,}文字)")

if __name__ == "__main__":
    main()

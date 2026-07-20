"""ブリーフィング係 v2(二層知識版): 分析YAML+仕様書の章を「事実のみ」の資料に圧縮する

タスク指示書と、二層の知識(①分析YAML=構造の事実 ②仕様書の章=統合された仕様)を
Geminiに読ませ、Leadに渡すためのコンパクトな事実資料を作る。意見・推奨は書かせない。

使い方:
  uv run python src/adv_ai_orchestrator/build_briefing.py out/specs/ADV-RES-001.json Runtime/Resource Editor/Resource
  (第1引数: 指示書JSON / 第2引数以降: 読ませる分析フォルダ)
  docs/naninovel-spec/ にある仕様書の章は毎回すべて自動で同梱される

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
SPEC_ROOT = Path("docs/naninovel-spec")
OUT_ROOT = Path("out/briefings")
MAX_INPUT_CHARS = 500_000  # 安全弁(Gemini無料枠のレート制限対策)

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

    chunks = []

    # 第1層: 仕様書の章(統合された知識)
    spec_count = 0
    if SPEC_ROOT.exists():
        for s in sorted(SPEC_ROOT.glob("*.md")):
            chunks.append(f"===== 仕様書: {s.name} =====\n" + s.read_text(encoding="utf-8"))
            spec_count += 1

    # 第2層: 対象フォルダの分析YAML(構造の事実)
    yaml_count = 0
    for folder in folders:
        for y in sorted((ANALYSIS_ROOT / folder).rglob("*.yaml")):
            chunks.append(f"===== 分析YAML: {y.relative_to(ANALYSIS_ROOT)} =====\n"
                          + y.read_text(encoding="utf-8"))
            yaml_count += 1

    material = "\n\n".join(chunks)
    print(f"収集: 仕様書{spec_count}章 + 分析YAML{yaml_count}枚({len(material):,}文字)")
    if yaml_count == 0 and spec_count == 0:
        print("原料が見つかりません。フォルダ名を確認してください")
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
        "詳細化・実行判断するために必要な【事実だけ】を、資料から抽出してください。\n"
        "資料は二層: 「仕様書」(領域の統合知識)と「分析YAML」(個別ファイルの構造事実)。\n"
        "\n"
        "絶対のルール:\n"
        "- 意見・推奨・設計判断・「〜すべき」「〜が良い」という表現を一切書かない\n"
        "- 資料に書かれていないことを書かない(あなたの一般知識で補完しない)\n"
        "- すべての事実に出典(仕様書名またはYAMLのファイルパス)を付ける\n"
        "- タスクに無関係な事実は省く\n"
        "- 仕様書の「制約・注意点」にある実戦確認済みの罠は、タスクに関係する限り必ず含める\n"
        "\n"
        "出力フォーマット(Markdown):\n"
        "# ブリーフィング: " + task_id + "\n"
        "## タスクに関係するシンボルと事実\n"
        "- <シンボル名>(<出典>): 責務 / 状態保持の有無 / 拡張ポイント\n"
        "## 指示書の受け入れ条件に直接関係する事実\n"
        "- <条件の要旨> → <関係する事実と出典>\n"
        "## 関係する制約・既知の罠\n"
        "- <制約や罠の内容>(<出典>)\n"
        "## 情報が不足している領域\n"
        "- <資料からは判明しないこと>(推測はしない。不足の申告のみ)\n"
        "\n"
        f"【タスク指示書】\n{json.dumps(spec, ensure_ascii=False, indent=2)}\n\n"
        f"【資料】\n{material}"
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

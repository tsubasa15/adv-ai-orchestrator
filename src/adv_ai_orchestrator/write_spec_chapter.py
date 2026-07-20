"""Naninovel仕様書工場: 分析YAML+深掘り回答から、仕様書の1章をDeepSeekに書かせる

使い方:
  uv run python src/adv_ai_orchestrator/write_spec_chapter.py "章タイトル" 出力名 フォルダ [フォルダ...]
例:
  uv run python src/adv_ai_orchestrator/write_spec_chapter.py "リソース供給とAddressables" resource-provider Runtime/Resource Editor/Resource

原料: out/analysis/<指定フォルダ>のYAML全部 + out/deep_dive/の全回答(実戦知識)
出力: docs/naninovel-spec/<出力名>.md
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

ANALYSIS_ROOT = Path("out/analysis")
DEEP_DIVE_ROOT = Path("out/deep_dive")
OUT_ROOT = Path("docs/naninovel-spec")
MAX_INPUT_CHARS = 400_000

def main() -> None:
    if len(sys.argv) < 4:
        print('使い方: write_spec_chapter.py "章タイトル" 出力名 フォルダ [フォルダ...]')
        sys.exit(1)

    title = sys.argv[1]
    slug = sys.argv[2]
    folders = sys.argv[3:]

    chunks = []
    yaml_count = 0
    for folder in folders:
        for y in sorted((ANALYSIS_ROOT / folder).rglob("*.yaml")):
            chunks.append(f"===== 分析YAML: {y.relative_to(ANALYSIS_ROOT)} =====\n"
                          + y.read_text(encoding="utf-8"))
            yaml_count += 1

    dive_count = 0
    if DEEP_DIVE_ROOT.exists():
        for d in sorted(DEEP_DIVE_ROOT.glob("*.md")):
            chunks.append(f"===== 深掘り回答(ソース精読の記録): {d.name} =====\n"
                          + d.read_text(encoding="utf-8"))
            dive_count += 1

    material = "\n\n".join(chunks)
    print(f"原料: 分析YAML {yaml_count}枚 + 深掘り回答 {dive_count}本({len(material):,}文字)")
    if yaml_count == 0:
        print("分析YAMLが見つかりません。フォルダ名を確認してください")
        sys.exit(1)
    if len(material) > MAX_INPUT_CHARS:
        print(f"警告: 原料が大きすぎます({len(material):,} > {MAX_INPUT_CHARS:,})。フォルダを絞ってください")
        sys.exit(1)

    writer = ChatOpenAI(
        base_url=os.environ["DEEPSEEK_BASE_URL"],
        model=os.environ["DEEPSEEK_MODEL"],
        api_key=os.environ["DEEPSEEK_API_KEY"],
        max_tokens=8192,
    )

    prompt = (
        "あなたはUnityエンジン解析チームのテクニカルライターです。\n"
        f"Naninovelの内部仕様書のうち「{title}」の章を、添付の分析資料だけを根拠にMarkdownで執筆してください。\n"
        "\n"
        "絶対のルール:\n"
        "- 根拠は添付資料のみ。あなたの一般知識で補完・断定しない\n"
        "- すべての事実に出典(ファイルパス、可能ならクラス名・メソッド名)を付ける\n"
        "- 資料に無いことは「情報不足(要追加分析)」と正直に書く\n"
        "- 読者は「このエンジンの上に自作基盤を安全に構築したいエンジニア」。拡張ポイントと制約を重視する\n"
        "- 深掘り回答には実戦で確認済みの重要知見が含まれる。積極的に反映する\n"
        "\n"
        "章構成(この見出し順で):\n"
        "# " + title + "\n"
        "## 概要(この領域は何をしているか、3〜5文)\n"
        "## 主要クラスと責務(表形式: クラス / 責務 / 出典)\n"
        "## 仕組みの流れ(処理がどう連鎖するか)\n"
        "## 拡張ポイント(自作基盤から差し替え・拡張できる箇所の一覧)\n"
        "## 制約・注意点(ハードコードされた挙動、ハマりどころ、実戦で確認された罠)\n"
        "## 情報不足の領域(この章の記述で根拠が足りない部分の申告)\n"
        "\n"
        f"【分析資料】\n{material}"
    )

    print("DeepSeekが執筆中(1〜3分)...")
    resp = writer.invoke(prompt)
    text = (resp.content or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("markdown"):
            text = text[8:]
        text = text.strip()

    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    out_path = OUT_ROOT / f"{slug}.md"
    out_path.write_text(text + "\n", encoding="utf-8")
    print(f"保存: {out_path}({len(text):,}文字)")

    usage = getattr(resp, "usage_metadata", None)
    if usage:
        print(f"トークン: 入力 {usage['input_tokens']} / 出力 {usage['output_tokens']}")

if __name__ == "__main__":
    main()

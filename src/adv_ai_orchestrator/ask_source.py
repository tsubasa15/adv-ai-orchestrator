"""深掘り質問ツール: Naninovelのソースを丸ごと読ませて、特定の質問に出典付きで答えさせる

使い方:
  uv run python src/adv_ai_orchestrator/ask_source.py "質問文" <パス> [<パス>...]
  パスはNaninovelパッケージルートからの相対。ファイルでもフォルダでもOK(フォルダは配下の.cs全部)

例:
  uv run python src/adv_ai_orchestrator/ask_source.py "BGMのイントロ付きループは可能か" Runtime/Audio

出力: out/deep_dive/ に回答Markdownを保存し、画面にも表示
"""
import os
import re
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

NANINOVEL_ROOT = Path.home() / "Projects/Iono.V2/Packages/com.elringus.naninovel"
OUT_ROOT = Path("out/deep_dive")
MAX_INPUT_CHARS = 150_000  # コンテキスト安全弁

def collect(paths: list[str]) -> list[Path]:
    files: list[Path] = []
    for p in paths:
        target = NANINOVEL_ROOT / p
        if target.is_dir():
            files.extend(sorted(target.rglob("*.cs")))
        elif target.exists():
            files.append(target)
        else:
            print(f"見つかりません: {target}")
    return files

def main() -> None:
    if len(sys.argv) < 3:
        print('使い方: ask_source.py "質問文" <パス> [<パス>...]')
        sys.exit(1)

    question = sys.argv[1]
    files = collect(sys.argv[2:])
    if not files:
        sys.exit(1)

    chunks = []
    for f in files:
        rel = f.relative_to(NANINOVEL_ROOT)
        chunks.append(f"===== {rel} =====\n" + f.read_text(encoding="utf-8", errors="ignore"))
    material = "\n\n".join(chunks)
    print(f"読み込み: {len(files)}ファイル({len(material):,}文字)")
    if len(material) > MAX_INPUT_CHARS:
        print(f"警告: 大きすぎます({len(material):,} > {MAX_INPUT_CHARS:,})。対象を絞ってください")
        sys.exit(1)

    qwen = ChatOpenAI(
        base_url=os.environ["QWEN_BASE_URL"],
        model=os.environ["QWEN_MODEL"],
        api_key="local-no-key",
        max_tokens=8192,
    )

    print("Qwenがソースを精読中(数分かかることがあります)...")
    resp = qwen.invoke(
        "あなたはUnityエンジン解析の専門家です。\n"
        "以下のソースコードだけを根拠に、質問に日本語で答えてください。\n"
        "\n"
        "絶対のルール:\n"
        "- ソースに書かれていないことは推測しない。一般知識で補完しない\n"
        "- 根拠には必ず出典(ファイル名と、該当するメソッド名・プロパティ名・引数名)を添える\n"
        "- 該当する記述がソースに存在しない場合は「このソース範囲には該当する実装が見つからない」と明記する\n"
        "- 回答の最後に「確信度: high / medium / low」を1行で付ける\n"
        "\n"
        f"【質問】{question}\n\n"
        f"【ソースコード({len(files)}ファイル)】\n{material}"
    )

    answer = resp.content or ""
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^\w]+", "_", question)[:40].strip("_")
    out_path = OUT_ROOT / f"{time.strftime('%Y%m%d_%H%M')}_{slug}.md"
    out_path.write_text(f"# 質問: {question}\n\n{answer}\n", encoding="utf-8")

    print("\n=== 回答 ===")
    print(answer)
    print(f"\n保存: {out_path}")

if __name__ == "__main__":
    main()

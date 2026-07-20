"""Naninovel分析工場 v2: C#ソースをQwenに読ませ、出典付き構造化YAMLとして回収する

使い方:
  通常分析:   uv run python src/adv_ai_orchestrator/analyze_naninovel.py Runtime/Audio
              uv run python src/adv_ai_orchestrator/analyze_naninovel.py .
  隔離品再挑戦: uv run python src/adv_ai_orchestrator/analyze_naninovel.py --retry

v2の改良:
  - プロンプトにYAML引用符ルールを追加([属性]表記でYAMLが壊れる問題への対策)
  - YAML検品NG時、その場で1回だけ自動で書き直させる(自動リトライ)
  - --retry: 隔離品(.raw.txt)だけを対象に再分析。成功したら隔離品を削除
  - 終了時にサイズ超過でスキップされたファイルの一覧を表示(欠けの見える化)
"""
import os
import sys
import time
from pathlib import Path

import yaml
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

NANINOVEL_ROOT = Path.home() / "Projects/Iono.V2/Packages/com.elringus.naninovel"
OUT_ROOT = Path("out/analysis")
MAX_FILE_CHARS = 60000  # これを超える巨大ファイルは保留(別途分割対応)

qwen = ChatOpenAI(
    base_url=os.environ["QWEN_BASE_URL"],
    model=os.environ["QWEN_MODEL"],
    api_key="local-no-key",
    max_tokens=4096,
)

PROMPT_TEMPLATE = """あなたはUnityエンジン解析の専門家です。
以下のNaninovelのC#ソースファイルを分析し、結果をYAML形式だけで出力してください。
説明文・前置き・コードフェンス(```)は一切不要です。YAML本文のみを出力すること。

ルール:
- 推測で書かない。このファイルに書かれていることだけを根拠にする
- 確信が持てない項目は confidence を low にする
- dependencies はこのファイルが参照している型・サービスのうち重要なもの
- extension_points は外部から差し替え・拡張できる箇所(interface、virtual、設定など)。なければ空リスト
- YAML文法の注意: purpose と notes の値は必ずダブルクォート(\")で囲むこと。
  特に [ で始まる文章(属性名など)を引用符なしで書くとYAMLが壊れるため厳守

出力フォーマット:
file: {rel_path}
symbols:
  - name: <主要な型名>
    kind: <class / interface / enum など>
    purpose: "<一言の責務(日本語)>"
    stateful: <true / false>
    dependencies: [<型名>, ...]
    extension_points: [<説明>, ...]
notes: "<実装上の重要な注意点があれば日本語で。なければ省略可>"
confidence: <high / medium / low>

--- ソースコード({rel_path}) ---
{source}
"""

FIX_TEMPLATE = """あなたが出力した以下のテキストは、YAMLとして解析できませんでした。
解析エラー: {error}

内容は変えず、YAML文法の問題だけを修正して、YAML本文のみを再出力してください。
特に、値が [ で始まる場合や記号を含む場合はダブルクォートで囲むこと。
コードフェンスや説明文は不要です。

--- 修正対象 ---
{broken}
"""

def strip_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("yaml"):
            text = text[4:]
        text = text.strip()
    return text

def analyze_one(cs_file: Path, rel_path: str) -> tuple[str, str]:
    """1ファイルを分析。(状態, 出力テキスト)を返す。状態: ok / fixed / broken / too_large"""
    source = cs_file.read_text(encoding="utf-8", errors="ignore")
    if len(source) > MAX_FILE_CHARS:
        return "too_large", f"{len(source)} chars"

    resp = qwen.invoke(PROMPT_TEMPLATE.format(rel_path=rel_path, source=source))
    text = strip_fences(resp.content or "")
    try:
        yaml.safe_load(text)
        return "ok", text
    except yaml.YAMLError as e:
        # 自動リトライ: 壊れた出力を添えて1回だけ書き直させる
        resp2 = qwen.invoke(FIX_TEMPLATE.format(error=str(e)[:300], broken=text))
        text2 = strip_fences(resp2.content or "")
        try:
            yaml.safe_load(text2)
            return "fixed", text2
        except yaml.YAMLError:
            return "broken", text2

def target_files(arg: str) -> list[Path]:
    """通常モード: 対象フォルダの.cs一覧"""
    target_dir = NANINOVEL_ROOT / arg
    if not target_dir.exists():
        print(f"フォルダが見つかりません: {target_dir}")
        sys.exit(1)
    return sorted(target_dir.rglob("*.cs"))

def quarantined_files() -> list[Path]:
    """--retryモード: 隔離品(.raw.txt)に対応する.cs一覧"""
    result = []
    for raw in sorted(OUT_ROOT.rglob("*.raw.txt")):
        rel = str(raw.relative_to(OUT_ROOT))[: -len(".raw.txt")]
        cs = NANINOVEL_ROOT / rel
        if cs.exists():
            result.append(cs)
        else:
            print(f"警告: 隔離品に対応するソースが見つかりません: {rel}")
    return result

def main() -> None:
    retry_mode = len(sys.argv) > 1 and sys.argv[1] == "--retry"
    if retry_mode:
        files = quarantined_files()
        print(f"隔離品の再挑戦: {len(files)}件")
    else:
        target = sys.argv[1] if len(sys.argv) > 1 else "Runtime/Audio"
        files = target_files(target)
        print(f"対象: {target}({len(files)}ファイル)")

    done = fixed = skipped = failed = 0
    too_large: list[str] = []
    t_start = time.time()

    for i, cs_file in enumerate(files, 1):
        rel_path = str(cs_file.relative_to(NANINOVEL_ROOT))
        out_path = OUT_ROOT / (rel_path + ".yaml")
        raw_path = OUT_ROOT / (rel_path + ".raw.txt")

        if out_path.exists() and not retry_mode:
            skipped += 1
            continue

        t0 = time.time()
        print(f"[{i}/{len(files)}] {rel_path} ...", flush=True)
        try:
            status, text = analyze_one(cs_file, rel_path)
        except Exception as e:
            print(f"    エラー: {e}")
            failed += 1
            continue

        if status == "too_large":
            print(f"    SKIP_TOO_LARGE: {text}")
            too_large.append(rel_path)
            continue

        out_path.parent.mkdir(parents=True, exist_ok=True)
        if status in ("ok", "fixed"):
            out_path.write_text(text + "\n", encoding="utf-8")
            if raw_path.exists():
                raw_path.unlink()  # 回収成功、隔離品を撤去
            if status == "fixed":
                fixed += 1
                print(f"    OK(自動修正で回収, {time.time() - t0:.0f}秒)")
            else:
                done += 1
                print(f"    OK({time.time() - t0:.0f}秒)")
        else:
            raw_path.parent.mkdir(parents=True, exist_ok=True)
            raw_path.write_text(text + "\n", encoding="utf-8")
            failed += 1
            print(f"    YAML検品NG(自動修正も失敗) → 隔離継続({time.time() - t0:.0f}秒)")

    elapsed = time.time() - t_start
    print("\n--- 集計 ---")
    print(f"新規分析: {done} / 自動修正で回収: {fixed} / スキップ(分析済): {skipped} / 失敗: {failed}")
    if too_large:
        print(f"サイズ超過で未分析({len(too_large)}件):")
        for name in too_large:
            print(f"  - {name}")
    print(f"所要時間: {elapsed / 60:.1f}分")
if __name__ == "__main__":
    main()

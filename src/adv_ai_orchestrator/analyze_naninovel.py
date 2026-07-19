"""Naninovel分析工場: C#ソースをQwenに読ませ、出典付き構造化YAMLとして回収する

使い方:
  uv run python src/adv_ai_orchestrator/analyze_naninovel.py Runtime/Audio
  (引数はパッケージルートからの相対フォルダ。省略時は Runtime/Audio)

特徴:
  - 分析済みファイル(out/analysis/に同名.yamlがあるもの)はスキップ → 中断・再開が自由
  - YAMLとして読めるかを機械検証。壊れていたら .raw.txt として隔離保存
  - 進捗と所要時間を実況表示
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
MAX_FILE_CHARS = 60000  # これを超える巨大ファイルは今は保留(別途分割対応)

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

出力フォーマット:
file: {rel_path}
symbols:
  - name: <主要な型名>
    kind: <class / interface / enum など>
    purpose: <一言の責務(日本語)>
    stateful: <true / false>
    dependencies: [<型名>, ...]
    extension_points: [<説明>, ...]
notes: <実装上の重要な注意点があれば日本語で。なければ省略可>
confidence: <high / medium / low>

--- ソースコード({rel_path}) ---
{source}
"""

def analyze_one(cs_file: Path, rel_path: str) -> tuple[bool, str]:
    """1ファイルを分析。(成功したか, 出力テキスト)を返す"""
    source = cs_file.read_text(encoding="utf-8", errors="ignore")
    if len(source) > MAX_FILE_CHARS:
        return False, f"SKIP_TOO_LARGE: {len(source)} chars"
    resp = qwen.invoke(PROMPT_TEMPLATE.format(rel_path=rel_path, source=source))
    text = (resp.content or "").strip()
    # 万一コードフェンスで囲んできた場合は剥がす
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("yaml"):
            text = text[4:]
        text = text.strip()
    return True, text

def main() -> None:
    target = sys.argv[1] if len(sys.argv) > 1 else "Runtime/Audio"
    target_dir = NANINOVEL_ROOT / target
    if not target_dir.exists():
        print(f"フォルダが見つかりません: {target_dir}")
        sys.exit(1)

    files = sorted(target_dir.rglob("*.cs"))
    print(f"対象: {target}({len(files)}ファイル)")

    done = skipped = failed = 0
    t_start = time.time()

    for i, cs_file in enumerate(files, 1):
        rel_path = str(cs_file.relative_to(NANINOVEL_ROOT))
        out_path = OUT_ROOT / (rel_path + ".yaml")
        raw_path = OUT_ROOT / (rel_path + ".raw.txt")

        if out_path.exists():
            skipped += 1
            continue

        t0 = time.time()
        print(f"[{i}/{len(files)}] {rel_path} ...", flush=True)
        try:
            ok, text = analyze_one(cs_file, rel_path)
        except Exception as e:
            print(f"    エラー: {e}")
            failed += 1
            continue

        if not ok:
            print(f"    {text}")
            failed += 1
            continue

        out_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            yaml.safe_load(text)  # 機械が読める形かの検品
            out_path.write_text(text + "\n", encoding="utf-8")
            done += 1
            print(f"    OK({time.time() - t0:.0f}秒)")
        except yaml.YAMLError:
            raw_path.parent.mkdir(parents=True, exist_ok=True)
            raw_path.write_text(text + "\n", encoding="utf-8")
            failed += 1
            print(f"    YAML検品NG → {raw_path.name} に隔離({time.time() - t0:.0f}秒)")

    elapsed = time.time() - t_start
    print("\n--- 集計 ---")
    print(f"新規分析: {done} / スキップ(分析済): {skipped} / 失敗・保留: {failed}")
    print(f"所要時間: {elapsed / 60:.1f}分")
    if done:
        print(f"1ファイル平均: {elapsed / done:.0f}秒")
    print(f"保存先: {OUT_ROOT}/{target}/")

if __name__ == "__main__":
    main()

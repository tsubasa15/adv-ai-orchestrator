"""Naninovelソースの測量: ファイル数・行数・フォルダ分布を機械的に把握する"""
from pathlib import Path
from collections import defaultdict

ROOT = Path.home() / "Projects/Iono.V2/Packages/com.elringus.naninovel"

files = sorted(ROOT.rglob("*.cs"))
total_lines = 0
by_folder = defaultdict(lambda: [0, 0])  # フォルダ → [ファイル数, 行数]
biggest = []

for f in files:
    lines = len(f.read_text(encoding="utf-8", errors="ignore").splitlines())
    total_lines += lines
    # ルート直下のフォルダ名(Runtime/Editor/E2E...)+1階層で集計
    rel = f.relative_to(ROOT)
    key = "/".join(rel.parts[:2]) if len(rel.parts) > 2 else rel.parts[0]
    by_folder[key][0] += 1
    by_folder[key][1] += lines
    biggest.append((lines, str(rel)))

print(f"C#ファイル総数: {len(files)}")
print(f"総行数: {total_lines:,}")
print(f"平均行数: {total_lines // max(len(files), 1)}")
print("\n--- フォルダ別(行数の多い順・上位20) ---")
for key, (n, ln) in sorted(by_folder.items(), key=lambda x: -x[1][1])[:20]:
    print(f"{ln:>8,}行 {n:>4}ファイル  {key}")
print("\n--- 巨大ファイル(上位10) ---")
for lines, name in sorted(biggest, reverse=True)[:10]:
    print(f"{lines:>6}行  {name}")

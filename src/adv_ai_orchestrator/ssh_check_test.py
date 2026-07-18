import os
import subprocess
from dotenv import load_dotenv

load_dotenv()

target = os.environ["WIN_SSH_TARGET"]
command = os.environ["WIN_CHECK_COMMAND"]

print(f"Windowsへ検品依頼中: {target}")
result = subprocess.run(
    ["ssh", target, command],
    capture_output=True, text=True, timeout=1800,  # 30分で諦める保険
)

print("--- Windowsからの報告 ---")
print(result.stdout)
print(f"終了コード: {result.returncode}")
print("合格" if result.returncode == 0 else "不合格(またはエラー)")

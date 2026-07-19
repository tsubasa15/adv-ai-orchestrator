"""ADV AI コックピット: 分析進捗・タスク成果物・パイプライン実行のGUI

起動: uv run streamlit run src/adv_ai_orchestrator/dashboard.py
停止: ターミナルで Ctrl + C
"""
import os
import subprocess
from collections import defaultdict
from pathlib import Path

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

NANINOVEL_ROOT = Path.home() / "Projects/Iono.V2/Packages/com.elringus.naninovel"
ANALYSIS_ROOT = Path("out/analysis")
TASKS_ROOT = Path("out/tasks")

st.set_page_config(page_title="ADV AI コックピット", layout="wide")
st.title("ADV AI コックピット")

# ===== サイドバー: システム状態 =====
with st.sidebar:
    st.header("システム状態")
    try:
        requests.get(os.environ["QWEN_BASE_URL"].rstrip("/") + "/models", timeout=3)
        st.success("Qwenサーバー: 営業中")
    except Exception:
        st.error("Qwenサーバー: 応答なし")
        st.caption("adv-local-llm で ./start_server.sh を実行してください")
    if st.button("状態を再確認"):
        st.rerun()

tab_analysis, tab_tasks, tab_run = st.tabs(
    ["分析工場", "タスク成果物", "パイプライン実行"])

# ===== タブ1: 分析工場の進捗とYAML閲覧 =====
with tab_analysis:
    st.subheader("Naninovel分析の進捗")
    if not NANINOVEL_ROOT.exists():
        st.warning("Naninovelソースが見つかりません(Iono.V2をcloneしてください)")
    else:
        cs_files = sorted(NANINOVEL_ROOT.rglob("*.cs"))
        by_folder = defaultdict(lambda: [0, 0])  # フォルダ → [総数, 分析済み]
        for f in cs_files:
            rel = f.relative_to(NANINOVEL_ROOT)
            key = "/".join(rel.parts[:2]) if len(rel.parts) > 2 else rel.parts[0]
            by_folder[key][0] += 1
            if (ANALYSIS_ROOT / (str(rel) + ".yaml")).exists():
                by_folder[key][1] += 1

        total = sum(v[0] for v in by_folder.values())
        done = sum(v[1] for v in by_folder.values())
        st.progress(done / max(total, 1),
                    text=f"全体: {done} / {total} ファイル分析済み")

        rows = [{"フォルダ": k, "分析済み": v[1], "総数": v[0],
                 "進捗": f"{v[1] * 100 // max(v[0], 1)}%"}
                for k, v in sorted(by_folder.items(), key=lambda x: -x[1][0])]
        st.dataframe(rows, use_container_width=True, height=300)

        st.subheader("分析結果を読む")
        yamls = sorted(ANALYSIS_ROOT.rglob("*.yaml"))
        if yamls:
            names = [str(y.relative_to(ANALYSIS_ROOT)) for y in yamls]
            choice = st.selectbox("ファイルを選択", names)
            st.code((ANALYSIS_ROOT / choice).read_text(encoding="utf-8"),
                    language="yaml")
        else:
            st.info("まだ分析結果がありません")

# ===== タブ2: タスク成果物の閲覧 =====
with tab_tasks:
    st.subheader("パイプラインの成果物")
    if not TASKS_ROOT.exists() or not any(TASKS_ROOT.iterdir()):
        st.info("まだタスクがありません")
    else:
        task_dirs = sorted([d for d in TASKS_ROOT.iterdir() if d.is_dir()],
                           key=lambda d: d.stat().st_mtime, reverse=True)
        task = st.selectbox("タスクを選択(新しい順)",
                            [d.name for d in task_dirs])
        tdir = TASKS_ROOT / task
        labels = {
            "spec.json": "Leadの作業指示書",
            "worker_plan.md": "Qwenの設計案",
            "check_report.txt": "機械検品レポート",
            "senior_review.md": "シニアレビュー",
        }
        for fname, label in labels.items():
            fp = tdir / fname
            if fp.exists():
                with st.expander(label, expanded=(fname == "senior_review.md")):
                    st.text(fp.read_text(encoding="utf-8"))

# ===== タブ3: パイプライン実行 =====
with tab_run:
    st.subheader("要件を投げてAIチームを動かす")
    st.caption("実行前チェック: Qwenサーバー営業中 / WindowsのUnityエディタは閉じる")
    requirement = st.text_area(
        "要件(日本語でOK)",
        placeholder="例: セーブデータにスキーマバージョン情報を持たせる最初の一歩を実装したい",
        height=100,
    )
    if st.button("パイプライン実行", type="primary", disabled=not requirement.strip()):
        log_box = st.empty()
        lines: list[str] = []
        proc = subprocess.Popen(
            ["uv", "run", "python", "src/adv_ai_orchestrator/pipeline_v2.py",
             requirement.strip()],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, bufsize=1,
        )
        for line in proc.stdout:
            lines.append(line.rstrip())
            log_box.code("\n".join(lines[-40:]))
        proc.wait()
        if proc.returncode == 0:
            st.success("完走しました。結果は「タスク成果物」タブで確認できます")
        else:
            st.error(f"異常終了(コード {proc.returncode})。ログを確認してください")

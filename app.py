import os

import streamlit as st

from utils.api_clients import load_env
from utils.checkpoint import load_checkpoint

load_env()
os.makedirs("checkpoints", exist_ok=True)

st.set_page_config(page_title="研究 Pipeline V3.1", layout="wide")
st.title("研究 Pipeline V3.1")

# ---------------------------------------------------------------------------
# Module registry: (sidebar label, checkpoint filename, completed statuses)
# ---------------------------------------------------------------------------
MODULES = [
    ("M0 定义范围",   "m0_scope.json",         ["completed"]),
    ("M1 素材箱",     "m1_materials_box.json",  ["completed"]),
    ("M2 放置素材",   "m2_placement.json",       ["confirmed"]),
    ("M2.5 元数据",   "m2_5_metadata.json",      ["confirmed"]),
    ("M3 Vault骨架",  "m3_vault.json",           ["completed"]),
    ("M4 证据提取",   "m4_evidence.json",        ["completed"]),
    ("M5 生成报告",   "m5_reports.json",         ["completed"]),
    ("M6 知识图谱",   "m6_canvas.json",          ["completed"]),
]


def _dot(status: str, done_statuses: list) -> str:
    if status in done_statuses:
        return "🟢"
    if status == "draft":
        return "🟡"
    return "⚪"


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
statuses = {fname: load_checkpoint(f"checkpoints/{fname}").get("status", "pending") for _, fname, _ in MODULES}

with st.sidebar:
    st.subheader("流程状态")
    for label, fname, done_statuses in MODULES:
        st.markdown(f"{_dot(statuses[fname], done_statuses)} {label}")

    st.divider()

    page = st.radio(
        "导航",
        options=[label for label, _, _ in MODULES],
        label_visibility="collapsed",
    )

# ---------------------------------------------------------------------------
# Gate: check if previous module is complete before rendering
# ---------------------------------------------------------------------------
def _prev_complete(idx: int) -> bool:
    if idx == 0:
        return True
    _, prev_fname, prev_done = MODULES[idx - 1]
    return statuses[prev_fname] in prev_done


page_idx = next(i for i, (label, _, _) in enumerate(MODULES) if label == page)

if not _prev_complete(page_idx):
    prev_label = MODULES[page_idx - 1][0]
    st.warning(f"请先完成「{prev_label}」后再进入此步骤。")
    st.stop()

# ---------------------------------------------------------------------------
# Route
# ---------------------------------------------------------------------------
if page == "M0 定义范围":
    from modules.m0_scope import render_m0
    render_m0()

elif page == "M1 素材箱":
    from modules.m1_materials_box import render_m1
    render_m1()

elif page == "M2 放置素材":
    from modules.m2_placement import render_m2
    render_m2()

elif page == "M2.5 元数据":
    from modules.m2_5_metadata import render_m2_5
    render_m2_5()

elif page == "M3 Vault骨架":
    from modules.m3_vault import render_m3
    render_m3()

elif page == "M4 证据提取":
    from modules.m4_evidence import render_m4
    render_m4()

elif page == "M5 生成报告":
    from modules.m5_reports import render_m5
    render_m5()

elif page == "M6 知识图谱":
    from modules.m6_knowledge_graph import render_m6
    render_m6()

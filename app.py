import os

import streamlit as st

from utils.api_clients import load_env
from utils.checkpoint import get_pipeline_status
from modules.m2_screening import get_m2_overall_status

load_env()
os.makedirs("checkpoints", exist_ok=True)

st.set_page_config(page_title="研究可行性与必要性评估", layout="wide")
st.title("研究可行性与必要性评估")

# ---------------------------------------------------------------------------
# Module registry: (sidebar label, checkpoint filename)
# ---------------------------------------------------------------------------
MODULES = [
    ("M0 搜索标准",   "m0_search_criteria.json"),
    ("M1 逻辑链",     "m1_logic_chain.json"),
    ("M2 文献检索",   "m2_search.json"),
    ("M3 PDF下载",    "m3_pdf.json"),
    ("M4 证据提取",   "m4_evidence.json"),
    ("M5 逻辑评估",   "m5_assessment.json"),
    ("M6 报告生成",   "m6_report.json"),
]

STATUS_DOT = {
    "completed":       "🟢",
    "candidates_ready":"🟢",
    "draft":           "🟡",
    "pending":         "🟡",
    "rolled_back":     "🟡",
    "unreadable":      "🟡",
}

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
pipeline_status = {
    item["file"]: item["status"]
    for item in get_pipeline_status("checkpoints")
}
# M2 uses per-dimension checkpoints; derive its status separately
pipeline_status["m2_search.json"] = get_m2_overall_status()

with st.sidebar:
    st.subheader("流程状态")
    for label, fname in MODULES:
        status = pipeline_status.get(fname, "not_started")
        dot = STATUS_DOT.get(status, "⚪")
        st.markdown(f"{dot} {label}")

    st.divider()

    page = st.radio(
        "导航",
        options=[label for label, _ in MODULES],
        label_visibility="collapsed",
    )

# ---------------------------------------------------------------------------
# Route
# ---------------------------------------------------------------------------
if page == "M0 搜索标准":
    from modules.m0_criteria import render_m0
    render_m0()

elif page == "M1 逻辑链":
    from modules.m1_logic_chain import render_m1
    render_m1()

elif page == "M2 文献检索":
    from modules.m2_screening import render_m2
    render_m2()

else:
    st.info("该模块尚未开发")

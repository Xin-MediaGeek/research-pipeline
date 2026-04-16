import json
import os

import streamlit as st

from utils.api_clients import search_all_databases
from utils.checkpoint import load_checkpoint, save_checkpoint
from utils.dedup import deduplicate
from utils.ris_parser import parse_ris_file

M0_CHECKPOINT = "checkpoints/m0_search_criteria.json"
M1_CHECKPOINT = "checkpoints/m1_logic_chain.json"
RIS_IMPORT_DIR = "ris_import"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _candidate_path(dim_id: str) -> str:
    return f"checkpoints/m2_candidates_{dim_id}.json"


def get_m2_overall_status() -> str:
    """Return a status string for the sidebar status indicator.

    Returns:
        "not_started"     – M1 not complete, or no dimensions
        "pending"         – at least one dimension is missing candidates
        "candidates_ready"– every dimension has a candidates_ready checkpoint
    """
    m1_state = load_checkpoint(M1_CHECKPOINT)
    if m1_state["status"] != "completed":
        return "not_started"
    dims = m1_state["payload"].get("logic_chain", {}).get("dimensions", [])
    if not dims:
        return "not_started"
    for dim in dims:
        state = load_checkpoint(_candidate_path(dim["id"]))
        if state.get("status") != "candidates_ready":
            return "pending"
    return "candidates_ready"


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def render_m2():
    st.header("M2 · 文献检索")

    m1_state = load_checkpoint(M1_CHECKPOINT)
    if m1_state["status"] != "completed":
        st.warning("请先完成 M1 逻辑链生成。")
        return

    logic_chain = m1_state["payload"].get("logic_chain", {})
    dimensions = logic_chain.get("dimensions", [])
    if not dimensions:
        st.warning("M1 逻辑链中没有维度，请返回 M1 重新生成。")
        return

    m0_state = load_checkpoint(M0_CHECKPOINT)
    m0_payload = m0_state.get("payload", {})

    tab_labels = [f"{dim['id']} · {dim.get('name', '')}" for dim in dimensions]
    tabs = st.tabs(tab_labels)

    for tab, dim in zip(tabs, dimensions):
        with tab:
            _render_dim_tab(dim, m0_payload)


# ---------------------------------------------------------------------------
# Per-dimension tab
# ---------------------------------------------------------------------------

def _render_dim_tab(dim: dict, m0_payload: dict):
    dim_id = dim["id"]
    checkpoint_path = _candidate_path(dim_id)

    # Dimension info (read-only)
    st.markdown(f"**核心主张**：{dim.get('core_claim', '')}")
    st.markdown(f"**类型**：{dim.get('chain_type', '')}")

    kw_groups = dim.get("search_keywords", [])
    if kw_groups:
        st.markdown("**关键词组合**：")
        for i, group in enumerate(kw_groups, 1):
            st.markdown(f"- 组{i}：`{' + '.join(group)}`")
    else:
        st.caption("该维度暂无关键词，无法进行 API 检索。")

    # RIS import directory status
    st.markdown("---")
    ris_dir = os.path.join(RIS_IMPORT_DIR, dim_id)
    ris_files = _list_ris_files(ris_dir)

    col_ris, _ = st.columns([3, 4])
    with col_ris:
        st.markdown(f"**RIS 导入目录**：`{ris_dir}/`")
    if ris_files:
        st.success(f"发现 {len(ris_files)} 个 RIS 文件：" + "、".join(f"`{f}`" for f in ris_files))
    else:
        st.caption(
            f"如需导入手动导出的文献，请将 RIS 文件放入 `{ris_dir}/` 目录，然后重新检索。"
        )

    # Candidate pool state
    state = load_checkpoint(checkpoint_path)
    if state.get("status") == "candidates_ready":
        _render_candidates_ready(dim_id, state, checkpoint_path)
        return

    st.markdown("---")
    if st.button("开始检索此维度", key=f"search_{dim_id}", type="primary"):
        _run_search(dim, m0_payload, checkpoint_path, ris_files, ris_dir)


# ---------------------------------------------------------------------------
# Candidates-ready view
# ---------------------------------------------------------------------------

def _render_candidates_ready(dim_id: str, state: dict, checkpoint_path: str):
    stats = state.get("stats", {})

    st.markdown("---")
    st.success("候选文献池已就绪")
    col1, col2, col3 = st.columns(3)
    col1.metric("API 检索（去重前）", stats.get("before_dedup", 0) - stats.get("ris_imported", 0))
    col2.metric("RIS 导入", stats.get("ris_imported", 0))
    col3.metric("去重后合计", stats.get("after_dedup", 0))

    with st.expander("检索日志"):
        log = state.get("search_log", [])
        if not log:
            st.caption("无 API 检索记录")
        for entry in log:
            icon = "✅" if not entry.get("error") else "❌"
            st.markdown(
                f"{icon} **{entry['database']}** | `{entry['keyword_group']}` → {entry['count']} 篇"
            )
            if entry.get("error"):
                st.caption(f"错误：{entry['error']}")

    col_btn1, col_btn2, _ = st.columns([1, 1, 5])
    with col_btn1:
        if st.button("进入摘要审查", key=f"review_{dim_id}", type="primary"):
            st.info("审查 UI 待开发")
    with col_btn2:
        if st.button("重新检索", key=f"redo_{dim_id}"):
            if os.path.exists(checkpoint_path):
                os.remove(checkpoint_path)
            st.rerun()


# ---------------------------------------------------------------------------
# Search execution
# ---------------------------------------------------------------------------

def _list_ris_files(ris_dir: str) -> list:
    if not os.path.isdir(ris_dir):
        return []
    return [f for f in os.listdir(ris_dir) if f.lower().endswith(".ris")]


def _run_search(dim: dict, m0_payload: dict, checkpoint_path: str, ris_files: list, ris_dir: str):
    dim_id = dim["id"]
    keyword_groups = dim.get("search_keywords", [])
    max_results = m0_payload.get("max_results_per_db", 50)

    year_start = m0_payload.get("year_start")
    year_end = m0_payload.get("year_end")
    year_range = (year_start, year_end) if year_start and year_end else None

    ris_papers: list = []
    ris_errors: list = []
    api_papers: list = []
    search_log: list = []

    with st.spinner(f"正在检索 {dim_id}，请稍候…"):
        # API search
        if keyword_groups:
            try:
                api_papers, search_log = search_all_databases(
                    keyword_groups, max_results, year_range
                )
            except Exception as exc:
                st.error(f"API 检索失败：{exc}")
                return

        # RIS import
        for ris_file in ris_files:
            filepath = os.path.join(ris_dir, ris_file)
            try:
                parsed = parse_ris_file(filepath)
                ris_papers.extend(parsed)
            except Exception as exc:
                ris_errors.append(f"`{ris_file}`：{exc}")

        all_papers = api_papers + ris_papers
        before_dedup = len(all_papers)

        deduped = deduplicate(all_papers)

        # Phase-1 stub: cross-dimension check (previously_included filled in phase 2)
        for paper in deduped:
            paper["previously_included"] = False

        stats = {
            "before_dedup": before_dedup,
            "after_dedup": len(deduped),
            "ris_imported": len(ris_papers),
        }

        save_checkpoint(checkpoint_path, {
            "status": "candidates_ready",
            "dimension_id": dim_id,
            "search_log": search_log,
            "candidates": deduped,
            "stats": stats,
        })

    # Show RIS parse warnings after spinner (they persist until next rerun)
    for err in ris_errors:
        st.warning(f"RIS 解析警告：{err}")

    st.rerun()

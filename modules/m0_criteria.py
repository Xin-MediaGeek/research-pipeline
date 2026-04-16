import streamlit as st
from utils.checkpoint import load_checkpoint, save_checkpoint

CHECKPOINT_PATH = "checkpoints/m0_search_criteria.json"

LANGUAGE_OPTIONS = ["English", "Chinese"]
DOC_TYPE_OPTIONS = ["Journal Article", "Conference Paper", "Review", "Preprint"]


def render_m0():
    st.header("M0 · 搜索标准设定")

    state = load_checkpoint(CHECKPOINT_PATH)

    if state["status"] == "completed":
        payload = state["payload"]
        st.success("搜索标准已保存")
        st.markdown(f"""
- **发表年份**：{payload.get('year_start')} — {payload.get('year_end')}
- **语言**：{', '.join(payload.get('languages', []))}
- **文献类型**：{', '.join(payload.get('doc_types', []))}
- **每数据库最大结果数**：{payload.get('max_results_per_db')}
- **显示 AI 建议**：{'是' if payload.get('show_ai_suggestions') else '否'}
        """)
        if st.button("修改标准"):
            save_checkpoint(CHECKPOINT_PATH, {
                "status": "pending",
                "timestamp": None,
                "payload": payload,
            })
            st.rerun()
        return

    existing = state.get("payload", {})

    with st.form("m0_form"):
        col1, col2 = st.columns(2)
        with col1:
            year_start = st.number_input(
                "发表年份（起）", min_value=1900, max_value=2030,
                value=existing.get("year_start", 2000), step=1,
            )
        with col2:
            year_end = st.number_input(
                "发表年份（止）", min_value=1900, max_value=2030,
                value=existing.get("year_end", 2025), step=1,
            )

        languages = st.multiselect(
            "语言",
            options=LANGUAGE_OPTIONS,
            default=existing.get("languages", ["English"]),
        )

        doc_types = st.multiselect(
            "文献类型",
            options=DOC_TYPE_OPTIONS,
            default=existing.get("doc_types", ["Journal Article", "Conference Paper"]),
        )

        max_results_per_db = st.number_input(
            "每数据库最大结果数",
            min_value=1, max_value=200,
            value=existing.get("max_results_per_db", 50), step=1,
        )

        show_ai_suggestions = st.checkbox(
            "显示 AI 建议",
            value=existing.get("show_ai_suggestions", True),
        )

        submitted = st.form_submit_button("保存搜索标准")

    if submitted:
        if not languages:
            st.error("请至少选择一种语言")
        elif not doc_types:
            st.error("请至少选择一种文献类型")
        else:
            save_checkpoint(CHECKPOINT_PATH, {
                "status": "completed",
                "timestamp": None,
                "payload": {
                    "year_start": int(year_start),
                    "year_end": int(year_end),
                    "languages": languages,
                    "doc_types": doc_types,
                    "max_results_per_db": int(max_results_per_db),
                    "show_ai_suggestions": show_ai_suggestions,
                },
            })
            st.rerun()

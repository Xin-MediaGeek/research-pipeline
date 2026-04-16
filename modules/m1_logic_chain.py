import json
import os
import re

import streamlit as st

from utils.api_clients import load_config, load_env, call_llm
from utils.checkpoint import load_checkpoint, save_checkpoint
from utils.obsidian_writer import write_markdown

M0_CHECKPOINT = "checkpoints/m0_search_criteria.json"
M1_CHECKPOINT = "checkpoints/m1_logic_chain.json"
M1_DRAFT = "checkpoints/m1_draft.json"
PROMPT_TEMPLATE_PATH = "prompts/m1_logic_chain.txt"

CHAIN_TYPE_OPTIONS = ["feasibility", "necessity"]

_M1_STATE_PREFIXES = ("kw_groups_", "kw_gen_", "m1_confirm_delete", "m1_auto_expand")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _format_criteria(payload: dict) -> str:
    return "\n".join([
        f"- 发表年份：{payload.get('year_start')} — {payload.get('year_end')}",
        f"- 语言：{', '.join(payload.get('languages', []))}",
        f"- 文献类型：{', '.join(payload.get('doc_types', []))}",
        f"- 每数据库最大结果数：{payload.get('max_results_per_db')}",
    ])


def _parse_llm_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r'^```(?:json)?\s*', '', text)
    text = re.sub(r'\s*```$', '', text)
    return json.loads(text)


def _write_obsidian_note(research_direction: str, logic_chain: dict):
    config = load_config()
    vault = config["paths"]["vault"]
    safe_name = re.sub(r'[\\/:*?"<>|]', '_', research_direction[:50])
    filepath = os.path.join(vault, "逻辑链", f"{safe_name}.md")

    lines = [
        f"# 逻辑链：{research_direction}\n\n",
        f"**研究问题概括**：{logic_chain.get('research_question_summary', '')}\n\n",
        "## 逻辑叙述\n\n",
        logic_chain.get("logic_chain_narrative", "") + "\n\n",
        "## 维度详情\n\n",
    ]
    for dim in logic_chain.get("dimensions", []):
        lines += [
            f"### {dim['id']} · {dim.get('name', '')}\n\n",
            f"**类型**：{dim.get('chain_type', '')}\n\n",
            f"**核心主张**：{dim.get('core_claim', '')}\n\n",
            f"**依赖维度**：{', '.join(dim.get('depends_on', [])) or '无'}\n\n",
            f"**理据**：{dim.get('rationale', '')}\n\n",
            "**搜索关键词**：\n\n",
        ]
        for idx, group in enumerate(dim.get("search_keywords", []), 1):
            lines.append(f"- 组{idx}：{' + '.join(group)}\n")
        lines.append("\n")

    write_markdown(filepath, "".join(lines))


def _reset_m1():
    """Delete both M1 checkpoint files to return to the initial input state."""
    for path in (M1_DRAFT, M1_CHECKPOINT):
        if os.path.exists(path):
            os.remove(path)


def _clear_m1_session_state():
    for k in list(st.session_state.keys()):
        if k.startswith(_M1_STATE_PREFIXES):
            del st.session_state[k]


def _save_draft(research_direction: str, logic_chain: dict):
    save_checkpoint(M1_DRAFT, {
        "status": "draft",
        "timestamp": None,
        "payload": {
            "research_direction": research_direction,
            "logic_chain": logic_chain,
        },
    })


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def render_m1():
    st.header("M1 · 逻辑链生成")

    m0_state = load_checkpoint(M0_CHECKPOINT)
    if m0_state["status"] != "completed":
        st.warning("请先完成 M0 搜索标准设定。")
        return

    # Show reset button whenever an existing draft or completed state is present
    draft_exists = (
        os.path.exists(M1_DRAFT)
        and load_checkpoint(M1_DRAFT)["status"] == "draft"
    )
    completed_exists = (
        os.path.exists(M1_CHECKPOINT)
        and load_checkpoint(M1_CHECKPOINT)["status"] == "completed"
    )

    if draft_exists or completed_exists:
        col_btn, col_warn = st.columns([2, 5])
        with col_btn:
            if st.button("🔄 放弃当前逻辑链，重新输入研究方向"):
                _reset_m1()
                _clear_m1_session_state()
                st.rerun()
        with col_warn:
            st.warning("此操作会清除当前逻辑链")

    m1_state = load_checkpoint(M1_CHECKPOINT)
    if m1_state["status"] == "completed":
        _render_completed(m1_state)
        return

    _render_generation(m0_state)


# ---------------------------------------------------------------------------
# Completed view
# ---------------------------------------------------------------------------

def _render_completed(m1_state: dict):
    payload = m1_state["payload"]
    logic_chain = payload.get("logic_chain", {})

    st.success("逻辑链已确认")
    st.markdown(f"**研究方向**：{payload.get('research_direction', '')}")
    st.markdown(f"**研究问题概括**：{logic_chain.get('research_question_summary', '')}")
    st.markdown("---")
    st.subheader("逻辑叙述")
    st.write(logic_chain.get("logic_chain_narrative", ""))
    st.subheader("维度列表")

    for dim in logic_chain.get("dimensions", []):
        with st.expander(f"{dim['id']} · {dim.get('name', '')}  ({dim.get('chain_type', '')})"):
            st.markdown(f"**核心主张**：{dim.get('core_claim', '')}")
            st.markdown(f"**依赖维度**：{', '.join(dim.get('depends_on', [])) or '无'}")
            st.markdown(f"**理据**：{dim.get('rationale', '')}")
            for i, group in enumerate(dim.get("search_keywords", []), 1):
                st.markdown(f"- 组{i}：`{' + '.join(group)}`")

    if st.button("重新生成"):
        for path in (M1_CHECKPOINT, M1_DRAFT):
            save_checkpoint(path, {"status": "pending", "timestamp": None, "payload": {}})
        _clear_m1_session_state()
        st.rerun()


# ---------------------------------------------------------------------------
# Generation form (no draft yet)
# ---------------------------------------------------------------------------

def _render_generation(m0_state: dict):
    draft_state = load_checkpoint(M1_DRAFT)
    if draft_state["status"] == "draft":
        _render_draft_editor(draft_state)
        return

    research_direction = st.text_area(
        "研究方向描述",
        height=150,
        placeholder="请描述您的研究方向，包括研究对象、研究方法、预期目标等...",
    )

    load_env()

    if st.button("生成逻辑链", type="primary"):
        if not research_direction.strip():
            st.error("请输入研究方向描述")
            return

        with st.spinner("正在调用 AI 生成逻辑链，请稍候..."):
            try:
                with open(PROMPT_TEMPLATE_PATH, "r", encoding="utf-8") as f:
                    template = f.read()

                prompt = template.format(
                    research_direction=research_direction,
                    search_criteria=_format_criteria(m0_state["payload"]),
                )
                raw = call_llm("reasoning", prompt)
                logic_chain = _parse_llm_json(raw)

                _clear_m1_session_state()
                save_checkpoint(M1_DRAFT, {
                    "status": "draft",
                    "timestamp": None,
                    "payload": {
                        "research_direction": research_direction,
                        "logic_chain": logic_chain,
                    },
                })
                st.rerun()
            except json.JSONDecodeError as e:
                st.error(f"AI 返回的 JSON 格式有误，请重试。错误：{e}")
            except Exception as e:
                st.error(f"生成失败：{e}")


# ---------------------------------------------------------------------------
# Draft editor – per-dimension editable form
# ---------------------------------------------------------------------------

def _sync_kw_to_state(dim_idx: int, n_groups: int, gen: int):
    """Read current text_input widget values back into kw_groups session state."""
    kw_state_key = f"kw_groups_{dim_idx}"
    st.session_state[kw_state_key] = [
        st.session_state.get(f"kw_{dim_idx}_{j}_g{gen}", "")
        for j in range(n_groups)
    ]


def _render_dim_editor(
    dim_idx: int,
    dim: dict,
    all_dim_ids: list,
    research_direction: str,
    logic_chain: dict,
):
    dimensions = logic_chain["dimensions"]

    # --- Keyword group state (per-dimension, persists across reruns) ---
    kw_state_key = f"kw_groups_{dim_idx}"
    kw_gen_key = f"kw_gen_{dim_idx}"
    if kw_state_key not in st.session_state:
        st.session_state[kw_state_key] = [
            "; ".join(g) for g in dim.get("search_keywords", [])
        ]
    if kw_gen_key not in st.session_state:
        st.session_state[kw_gen_key] = 0

    gen = st.session_state[kw_gen_key]
    groups = st.session_state[kw_state_key]

    # --- Editable fields ---
    new_name = st.text_input("名称", value=dim.get("name", ""), key=f"dn_{dim_idx}")
    new_chain_type = st.selectbox(
        "类型",
        options=CHAIN_TYPE_OPTIONS,
        index=CHAIN_TYPE_OPTIONS.index(dim.get("chain_type", "feasibility"))
        if dim.get("chain_type") in CHAIN_TYPE_OPTIONS else 0,
        key=f"dct_{dim_idx}",
    )
    new_core_claim = st.text_area(
        "核心主张", value=dim.get("core_claim", ""), key=f"dcc_{dim_idx}"
    )
    new_rationale = st.text_area(
        "理据", value=dim.get("rationale", ""), key=f"dr_{dim_idx}"
    )
    new_depends_on = st.multiselect(
        "依赖维度",
        options=[d for d in all_dim_ids if d != dim["id"]],
        default=[d for d in dim.get("depends_on", []) if d != dim["id"]],
        key=f"dd_{dim_idx}",
    )

    # --- Keyword groups (add / delete per group) ---
    st.markdown("**搜索关键词**（每组关键词用 ; 分隔）")
    kw_to_delete = None
    for j, group_val in enumerate(groups):
        col_kw, col_del = st.columns([9, 1])
        with col_kw:
            st.text_input(
                f"组 {j + 1}",
                value=group_val,
                key=f"kw_{dim_idx}_{j}_g{gen}",
                label_visibility="collapsed",
            )
        with col_del:
            if st.button("🗑️", key=f"del_kw_{dim_idx}_{j}_g{gen}", help="删除此组"):
                kw_to_delete = j

    if kw_to_delete is not None:
        _sync_kw_to_state(dim_idx, len(groups), gen)
        st.session_state[kw_state_key].pop(kw_to_delete)
        st.session_state[kw_gen_key] += 1
        st.rerun()

    if st.button("➕ 添加关键词组", key=f"add_kw_{dim_idx}"):
        _sync_kw_to_state(dim_idx, len(groups), gen)
        st.session_state[kw_state_key].append("")
        st.session_state[kw_gen_key] += 1
        st.rerun()

    st.markdown("---")

    # --- Save / Delete actions ---
    confirm_key = "m1_confirm_delete_idx"
    if st.session_state.get(confirm_key) == dim_idx:
        st.warning("⚠️ 确认删除此维度？此操作无法撤销。")
        col_confirm, col_cancel, _ = st.columns([1, 1, 5])
        with col_confirm:
            if st.button("确认删除", key=f"confirm_del_{dim_idx}", type="primary"):
                new_dims = [d for k, d in enumerate(dimensions) if k != dim_idx]
                logic_chain["dimensions"] = new_dims
                _save_draft(research_direction, logic_chain)
                _clear_m1_session_state()
                st.rerun()
        with col_cancel:
            if st.button("取消", key=f"cancel_del_{dim_idx}"):
                st.session_state[confirm_key] = None
                st.rerun()
    else:
        col_save, col_del, _ = st.columns([1, 1, 5])
        with col_save:
            if st.button("保存修改", key=f"save_{dim_idx}"):
                current_groups = [
                    st.session_state.get(f"kw_{dim_idx}_{j}_g{gen}", "")
                    for j in range(len(groups))
                ]
                updated_dim = {
                    "id": dim["id"],
                    "name": new_name,
                    "chain_type": new_chain_type,
                    "core_claim": new_core_claim,
                    "rationale": new_rationale,
                    "depends_on": new_depends_on,
                    "search_keywords": [
                        [k.strip() for k in g.split(";") if k.strip()]
                        for g in current_groups
                        if g.strip()
                    ],
                }
                new_dims = list(dimensions)
                new_dims[dim_idx] = updated_dim
                logic_chain["dimensions"] = new_dims
                _save_draft(research_direction, logic_chain)
                st.session_state[kw_state_key] = current_groups
                st.rerun()
        with col_del:
            if st.button("🗑️ 删除此维度", key=f"del_dim_{dim_idx}"):
                st.session_state[confirm_key] = dim_idx
                st.rerun()


def _render_draft_editor(draft_state: dict):
    payload = draft_state["payload"]
    research_direction = payload.get("research_direction", "")
    logic_chain = payload.get("logic_chain", {})
    dimensions = logic_chain.get("dimensions", [])

    if "m1_confirm_delete_idx" not in st.session_state:
        st.session_state["m1_confirm_delete_idx"] = None

    st.markdown(f"**研究方向**：{research_direction}")
    st.markdown(f"**研究问题概括**：{logic_chain.get('research_question_summary', '')}")
    st.markdown("---")
    st.subheader("逻辑叙述")
    st.write(logic_chain.get("logic_chain_narrative", ""))
    st.subheader("维度列表")

    all_dim_ids = [d["id"] for d in dimensions]

    # Pop auto-expand index so it only applies on the render immediately after adding
    auto_expand_idx = st.session_state.pop("m1_auto_expand_idx", None)

    for i, dim in enumerate(dimensions):
        with st.expander(
            f"{dim['id']} · {dim.get('name', '')}  ({dim.get('chain_type', '')})",
            expanded=(auto_expand_idx == i),
        ):
            _render_dim_editor(i, dim, all_dim_ids, research_direction, logic_chain)

    # --- Add new dimension ---
    if st.button("➕ 添加新维度"):
        next_id = f"D{len(dimensions) + 1}"
        new_dim = {
            "id": next_id,
            "name": "",
            "chain_type": "feasibility",
            "core_claim": "",
            "depends_on": [],
            "search_keywords": [],
            "rationale": "",
        }
        logic_chain["dimensions"] = list(dimensions) + [new_dim]
        _save_draft(research_direction, logic_chain)
        new_idx = len(dimensions)
        # Clear any stale state for this index so it initialises from the empty dim
        for k in (f"kw_groups_{new_idx}", f"kw_gen_{new_idx}"):
            st.session_state.pop(k, None)
        st.session_state["m1_auto_expand_idx"] = new_idx
        st.rerun()

    st.markdown("---")
    col1, col2 = st.columns([1, 5])
    with col1:
        if st.button("确认逻辑链", type="primary"):
            try:
                save_checkpoint(M1_CHECKPOINT, {
                    "status": "completed",
                    "timestamp": None,
                    "payload": {
                        "research_direction": research_direction,
                        "logic_chain": logic_chain,
                    },
                })
                _write_obsidian_note(research_direction, logic_chain)
                st.rerun()
            except Exception as e:
                st.error(f"保存失败：{e}")
    with col2:
        if st.button("重新生成"):
            save_checkpoint(M1_DRAFT, {"status": "pending", "timestamp": None, "payload": {}})
            _clear_m1_session_state()
            st.rerun()

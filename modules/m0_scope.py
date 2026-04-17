import json
import os
import subprocess

import streamlit as st

from utils.api_clients import load_config
from utils.checkpoint import load_checkpoint, save_checkpoint

CHECKPOINT = "checkpoints/m0_scope.json"
SCOPE_FILE = "checkpoints/scope_definition.json"
LETTERS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")


def _load_scope() -> dict:
    if os.path.exists(SCOPE_FILE):
        with open(SCOPE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"research_direction": "", "description": "", "layers": []}


def _save_scope(scope: dict) -> None:
    os.makedirs("checkpoints", exist_ok=True)
    with open(SCOPE_FILE, "w", encoding="utf-8") as f:
        json.dump(scope, f, ensure_ascii=False, indent=2)


def _auto_commit(message: str) -> None:
    config = load_config()
    if not config.get("git", {}).get("auto_commit", False):
        return
    try:
        subprocess.run(["git", "add", "-A"], capture_output=True)
        subprocess.run(["git", "commit", "-m", message], capture_output=True)
    except Exception:
        pass


def _validate(scope: dict) -> list:
    errors = []
    if not scope.get("research_direction", "").strip():
        errors.append("研究方向名称不能为空")
    if not scope.get("layers"):
        errors.append("至少需要 1 个逻辑链层")
    for i, layer in enumerate(scope.get("layers", [])):
        if not layer.get("name", "").strip():
            errors.append(f"第 {i+1} 层名称不能为空")
        if not layer.get("aspects"):
            errors.append(f"第 {i+1} 层至少需要 1 个方面")
        for j, asp in enumerate(layer.get("aspects", [])):
            if not asp.get("name", "").strip():
                errors.append(f"第 {i+1} 层第 {j+1} 方面名称不能为空")
            if not asp.get("claim", "").strip():
                errors.append(f"第 {i+1} 层第 {j+1} 方面待证命题不能为空")
    return errors


def _sync_widgets_to_scope(scope: dict) -> None:
    """将当前 widget session state 值刷回 scope 字典。"""
    scope["research_direction"] = st.session_state.get("m0_direction", scope.get("research_direction", ""))
    scope["description"] = st.session_state.get("m0_description", scope.get("description", ""))
    for i, layer in enumerate(scope.get("layers", [])):
        layer["id"] = f"层{i+1}"
        layer["name"] = st.session_state.get(f"layer_name_{i}", layer.get("name", ""))
        layer["description"] = st.session_state.get(f"layer_desc_{i}", layer.get("description", ""))
        for j, asp in enumerate(layer.get("aspects", [])):
            asp["id"] = f"层{i+1}-{LETTERS[j]}"
            asp["name"] = st.session_state.get(f"asp_name_{i}_{j}", asp.get("name", ""))
            asp["claim"] = st.session_state.get(f"asp_claim_{i}_{j}", asp.get("claim", ""))


def _clear_layer_widget_keys() -> None:
    """清除所有层/方面的 widget key，让下次渲染用 scope 字典的值作为初始值。"""
    to_del = [k for k in st.session_state if k.startswith(("layer_", "asp_"))]
    for k in to_del:
        del st.session_state[k]


_TEMPLATE_EXAMPLE = """\
研究方向：在此填写研究方向名称
描述：在此填写研究背景（可选）

---层1 层名称---
A 方面名称 | 待证命题（一句话）
B 方面名称 | 待证命题（一句话）

---层2 层名称---
A 方面名称 | 待证命题
B 方面名称 | 待证命题
C 方面名称 | 待证命题\
"""


def _parse_template(text: str) -> dict | None:
    import re
    result = {"research_direction": "", "description": "", "layers": []}
    current_layer = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        # Research direction
        m = re.match(r"研究方向[：:]\s*(.+)", line)
        if m:
            result["research_direction"] = m.group(1).strip()
            continue

        # Description
        m = re.match(r"描述[：:]\s*(.+)", line)
        if m:
            result["description"] = m.group(1).strip()
            continue

        # Layer header: ---层N 名称--- or == 层N 名称 ==
        m = re.match(r"^[-=]{2,}\s*层\d*\s+(.+?)\s*[-=]{2,}$", line)
        if m:
            current_layer = {"id": "", "name": m.group(1).strip(), "description": "", "aspects": []}
            result["layers"].append(current_layer)
            continue

        # Aspect: "A 名称 | 命题"
        if current_layer:
            m = re.match(r"^([A-Z])\s+(.+?)\s*[|｜]\s*(.+)$", line)
            if m:
                current_layer["aspects"].append({
                    "id": "", "name": m.group(2).strip(), "claim": m.group(3).strip(),
                })

    if not result["research_direction"] and not result["layers"]:
        return None
    return result


def render_m0():
    st.header("M0 · 定义研究范围（Step 1）")

    # 只在首次进入页面时从磁盘加载
    if "m0_scope" not in st.session_state:
        st.session_state.m0_scope = _load_scope()

    scope = st.session_state.m0_scope
    cp = load_checkpoint(CHECKPOINT)

    if cp.get("status") == "completed":
        st.success("✅ 范围已保存并确认。如需修改，请在下方编辑后重新保存。")

    # ── 模板快速导入 ──
    with st.expander("📋 从模板快速填入（可选）", expanded=False):
        st.caption("按格式填写后点击「解析」，内容会自动填入下方表单（已有内容将被覆盖）。")
        tmpl = st.text_area("模板", value=_TEMPLATE_EXAMPLE, height=240, key="m0_template_input")
        if st.button("⚡ 解析并填入", key="m0_parse_template"):
            parsed = _parse_template(tmpl)
            if parsed:
                _sync_widgets_to_scope(scope)
                scope.update(parsed)
                _clear_layer_widget_keys()
                for k in ["m0_direction", "m0_description"]:
                    st.session_state.pop(k, None)
                st.success(f"解析成功：{len(parsed['layers'])} 层，共 {sum(len(l['aspects']) for l in parsed['layers'])} 个方面。")
                st.rerun()
            else:
                st.error("解析失败，请确认格式正确（研究方向行 / ---层N 名称--- / A 方面 | 命题）。")

    st.divider()

    # ── 基本信息（用 key= 让 Streamlit 管理状态）──
    if "m0_direction" not in st.session_state:
        st.session_state["m0_direction"] = scope.get("research_direction", "")
    if "m0_description" not in st.session_state:
        st.session_state["m0_description"] = scope.get("description", "")

    st.text_input("研究方向名称", key="m0_direction")
    st.text_area("研究方向描述", height=100, key="m0_description")

    st.divider()
    st.subheader("逻辑链结构")

    # 用于捕捉结构操作（在循环内不能直接修改列表）
    action = None  # ("add_layer" | "del_layer" | "add_asp" | "del_asp", *args)

    layers = scope.get("layers", [])
    for i, layer in enumerate(layers):
        with st.expander(f"层 {i+1}：{layer.get('name', '（未命名）')}", expanded=True):

            if f"layer_name_{i}" not in st.session_state:
                st.session_state[f"layer_name_{i}"] = layer.get("name", "")
            if f"layer_desc_{i}" not in st.session_state:
                st.session_state[f"layer_desc_{i}"] = layer.get("description", "")

            st.text_input(f"层 {i+1} 名称", key=f"layer_name_{i}")
            st.text_input(f"层 {i+1} 描述（可选）", key=f"layer_desc_{i}")

            st.markdown("**方面列表**")
            aspects = layer.get("aspects", [])
            for j, asp in enumerate(aspects):
                if f"asp_name_{i}_{j}" not in st.session_state:
                    st.session_state[f"asp_name_{i}_{j}"] = asp.get("name", "")
                if f"asp_claim_{i}_{j}" not in st.session_state:
                    st.session_state[f"asp_claim_{i}_{j}"] = asp.get("claim", "")

                col1, col2, col3 = st.columns([3, 5, 1])
                with col1:
                    st.text_input(f"方面 {LETTERS[j]} 名称", key=f"asp_name_{i}_{j}")
                with col2:
                    st.text_input("待证命题", key=f"asp_claim_{i}_{j}")
                with col3:
                    st.write("")
                    st.write("")
                    if st.button("删除", key=f"del_asp_{i}_{j}"):
                        action = ("del_asp", i, j)

            if st.button(f"＋ 添加方面", key=f"add_asp_{i}"):
                action = ("add_asp", i)

            col_del, _ = st.columns([1, 5])
            with col_del:
                if st.button(f"删除第 {i+1} 层", key=f"del_layer_{i}"):
                    action = ("del_layer", i)

    if st.button("＋ 添加逻辑链层"):
        action = ("add_layer",)

    # ── 处理结构操作 ──
    if action:
        _sync_widgets_to_scope(scope)
        op = action[0]
        if op == "add_layer":
            scope["layers"].append({"id": "", "name": "", "description": "", "aspects": []})
        elif op == "del_layer":
            scope["layers"].pop(action[1])
        elif op == "add_asp":
            scope["layers"][action[1]]["aspects"].append({"id": "", "name": "", "claim": ""})
        elif op == "del_asp":
            scope["layers"][action[1]]["aspects"].pop(action[2])
        _clear_layer_widget_keys()
        st.rerun()

    st.divider()

    if st.button("💾 保存", type="primary"):
        _sync_widgets_to_scope(scope)
        errors = _validate(scope)
        if errors:
            for e in errors:
                st.error(e)
        else:
            _save_scope(scope)
            save_checkpoint(CHECKPOINT, {"status": "completed", "payload": {"scope_file": SCOPE_FILE}})
            _auto_commit("M0: 保存研究范围定义")
            st.success("保存成功！")
            st.rerun()

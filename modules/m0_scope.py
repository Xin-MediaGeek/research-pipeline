import json
import os
import subprocess

import streamlit as st

from utils.api_clients import load_config
from utils.checkpoint import load_checkpoint, save_checkpoint

CHECKPOINT = "checkpoints/m0_scope.json"
SCOPE_FILE = "checkpoints/scope_definition.json"


def _load_scope() -> dict:
    if os.path.exists(SCOPE_FILE):
        with open(SCOPE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "research_direction": "",
        "description": "",
        "layers": [],
    }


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


def _validate(scope: dict) -> list[str]:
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


def render_m0():
    st.header("M0 · 定义研究范围（Step 1）")

    scope = _load_scope()
    cp = load_checkpoint(CHECKPOINT)
    already_completed = cp.get("status") == "completed"

    if already_completed:
        st.success("✅ 范围已保存并确认。如需修改，请在下方编辑后重新保存。")

    # ── 基本信息 ──
    scope["research_direction"] = st.text_input(
        "研究方向名称",
        value=scope.get("research_direction", ""),
    )
    scope["description"] = st.text_area(
        "研究方向描述",
        value=scope.get("description", ""),
        height=100,
    )

    st.divider()
    st.subheader("逻辑链结构")

    # ── 层管理 ──
    layers = scope.get("layers", [])
    letters = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")

    new_layers = []
    for i, layer in enumerate(layers):
        with st.expander(f"层 {i+1}：{layer.get('name', '（未命名）')}", expanded=True):
            layer["id"] = f"层{i+1}"
            layer["name"] = st.text_input(
                f"层 {i+1} 名称", value=layer.get("name", ""), key=f"layer_name_{i}"
            )
            layer["description"] = st.text_input(
                f"层 {i+1} 描述（可选）",
                value=layer.get("description", ""),
                key=f"layer_desc_{i}",
            )

            st.markdown("**方面列表**")
            aspects = layer.get("aspects", [])
            new_aspects = []
            for j, asp in enumerate(aspects):
                asp["id"] = f"层{i+1}-{letters[j]}"
                col1, col2, col3 = st.columns([3, 5, 1])
                with col1:
                    asp["name"] = st.text_input(
                        f"方面 {letters[j]} 名称",
                        value=asp.get("name", ""),
                        key=f"asp_name_{i}_{j}",
                    )
                with col2:
                    asp["claim"] = st.text_input(
                        "待证命题",
                        value=asp.get("claim", ""),
                        key=f"asp_claim_{i}_{j}",
                    )
                with col3:
                    st.write("")
                    st.write("")
                    if st.button("删除", key=f"del_asp_{i}_{j}"):
                        continue
                new_aspects.append(asp)

            if st.button(f"＋ 添加方面", key=f"add_asp_{i}"):
                new_aspects.append({"id": "", "name": "", "claim": ""})

            layer["aspects"] = new_aspects

            col_del, _ = st.columns([1, 5])
            with col_del:
                if st.button(f"删除第 {i+1} 层", key=f"del_layer_{i}"):
                    continue
        new_layers.append(layer)

    scope["layers"] = new_layers

    if st.button("＋ 添加逻辑链层"):
        scope["layers"].append({"id": "", "name": "", "description": "", "aspects": []})
        st.rerun()

    st.divider()

    if st.button("💾 保存", type="primary"):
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

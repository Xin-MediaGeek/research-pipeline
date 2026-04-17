import json
import os
import subprocess

import streamlit as st

from utils.api_clients import load_config
from utils.checkpoint import load_checkpoint, save_checkpoint

CHECKPOINT = "checkpoints/m1_materials_box.json"
SCOPE_FILE = "checkpoints/scope_definition.json"


def _load_scope() -> dict:
    if not os.path.exists(SCOPE_FILE):
        return {}
    with open(SCOPE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _build_dir_plan(scope: dict, box_root: str) -> list[dict]:
    """Return list of {path, label, exists} for all directories to create."""
    plan = []
    letters = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    for layer in scope.get("layers", []):
        layer_id = layer.get("id", "")
        layer_name = layer.get("name", "")
        layer_dir = os.path.join(box_root, f"{layer_id}_{layer_name}")
        plan.append({"path": layer_dir, "label": f"{layer_id}_{layer_name}/", "exists": os.path.isdir(layer_dir)})
        for j, asp in enumerate(layer.get("aspects", [])):
            letter = letters[j] if j < len(letters) else str(j)
            asp_name = asp.get("name", "")
            asp_dir = os.path.join(layer_dir, f"{letter}_{asp_name}")
            plan.append({"path": asp_dir, "label": f"  {letter}_{asp_name}/", "exists": os.path.isdir(asp_dir)})

    common_dir = os.path.join(box_root, "_通用素材")
    plan.append({"path": common_dir, "label": "_通用素材/", "exists": os.path.isdir(common_dir)})
    return plan


def _auto_commit(message: str) -> None:
    config = load_config()
    if not config.get("git", {}).get("auto_commit", False):
        return
    try:
        subprocess.run(["git", "add", "-A"], capture_output=True)
        subprocess.run(["git", "commit", "-m", message], capture_output=True)
    except Exception:
        pass


def render_m1():
    st.header("M1 · 建立素材箱（Step 2）")

    cp_m0 = load_checkpoint("checkpoints/m0_scope.json")
    if cp_m0.get("status") != "completed":
        st.warning("请先完成 M0 定义研究范围。")
        return

    scope = _load_scope()
    if not scope:
        st.error("未找到 scope_definition.json，请重新完成 M0。")
        return

    config = load_config()
    box_root = config["paths"]["materials_box"]

    plan = _build_dir_plan(scope, box_root)

    st.subheader("即将创建的目录结构")
    st.text(f"根目录：{box_root}")
    for item in plan:
        icon = "✅" if item["exists"] else "➕"
        st.markdown(f"`{icon}` `{item['label']}`")

    st.divider()
    cp = load_checkpoint(CHECKPOINT)
    if cp.get("status") == "completed":
        st.success("✅ 素材箱已建立。如逻辑链有更新，点击下方按钮补充新增目录。")

    if st.button("📁 创建素材箱", type="primary"):
        created = []
        for item in plan:
            if not item["exists"]:
                os.makedirs(item["path"], exist_ok=True)
                created.append(item["label"])

        save_checkpoint(CHECKPOINT, {
            "status": "completed",
            "payload": {"box_root": box_root, "directories": [i["label"] for i in plan]},
        })
        _auto_commit("M1: 建立素材箱目录结构")

        if created:
            st.success(f"已创建 {len(created)} 个目录。")
        else:
            st.info("所有目录已存在，无需新建。")
        st.rerun()

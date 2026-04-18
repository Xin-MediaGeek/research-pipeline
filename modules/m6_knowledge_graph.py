import json
import os
import subprocess

import streamlit as st

from utils.api_clients import load_config
from utils.canvas_generator import generate_layer_canvas, generate_overview_canvas
from utils.checkpoint import load_checkpoint, save_checkpoint

CHECKPOINT = "checkpoints/m6_canvas.json"
SCOPE_FILE = "checkpoints/scope_definition.json"
MATRIX_FILE = "checkpoints/m4_evidence_matrix.json"


def _load_scope():
    if not os.path.exists(SCOPE_FILE):
        return {}
    with open(SCOPE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _load_matrix():
    if not os.path.exists(MATRIX_FILE):
        return {}
    with open(MATRIX_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _auto_commit(message):
    config = load_config()
    if not config.get("git", {}).get("auto_commit", False):
        return
    try:
        subprocess.run(["git", "add", "-A"], capture_output=True)
        subprocess.run(["git", "commit", "-m", message], capture_output=True)
    except Exception:
        pass


def render_m6():
    st.header("M6 · 知识图谱（Step 7）")

    cp_m5 = load_checkpoint("checkpoints/m5_reports.json")
    if cp_m5.get("status") != "completed":
        st.warning("请先完成 M5 生成报告。")
        return

    scope = _load_scope()
    config = load_config()
    vault_path = config["paths"]["vault"]
    layers = scope.get("layers", [])
    matrix = _load_matrix()
    cp = load_checkpoint(CHECKPOINT)
    payload = cp.get("payload", {"canvas_files": []})
    generated = payload.get("canvas_files", [])

    if cp.get("status") == "completed":
        st.success("✅ 所有知识图谱已生成。")

    st.info(
        "知识图谱以 **Obsidian Canvas** 格式生成（`.canvas` 文件），存放在 Vault 根目录，"
        "请在 Obsidian 中打开查看。"
    )
    st.markdown(f"**Canvas 存放路径：** `{os.path.abspath(vault_path)}`")

    st.subheader("各层知识图谱")

    for layer in layers:
        layer_id = layer.get("id", "")
        layer_name = layer.get("name", "")
        filename = f"知识图谱_{layer_id}_{layer_name}.canvas"
        exists = os.path.isfile(os.path.join(vault_path, filename))

        col_label, col_btn, col_status = st.columns([5, 2, 1])
        col_label.markdown(f"**{layer_id}: {layer_name}**")
        col_status.markdown("✅" if exists else "⏳")

        if col_btn.button("生成 Canvas", key=f"canvas_{layer_id}"):
            fname = generate_layer_canvas(vault_path, layer, matrix)
            if fname not in generated:
                generated.append(fname)
            payload["canvas_files"] = generated
            save_checkpoint(CHECKPOINT, {"status": "in_progress", "payload": payload})
            st.success(f"已生成：`{fname}`")
            st.rerun()

    st.divider()
    st.subheader("跨层总览图")
    overview_fname = "全逻辑链总览.canvas"
    overview_exists = os.path.isfile(os.path.join(vault_path, overview_fname))
    col_ov_label, col_ov_btn, col_ov_status = st.columns([5, 2, 1])
    col_ov_label.markdown("**全逻辑链总览**（各层论证状态 + 逻辑依赖链）")
    col_ov_status.markdown("✅" if overview_exists else "⏳")
    if col_ov_btn.button("生成总览 Canvas", key="canvas_overview"):
        fname = generate_overview_canvas(
            vault_path, layers, scope.get("research_direction", "")
        )
        if fname not in generated:
            generated.append(fname)
        payload["canvas_files"] = generated
        save_checkpoint(CHECKPOINT, {"status": "in_progress", "payload": payload})
        st.success(f"已生成：`{fname}`")
        st.rerun()

    st.divider()

    col_all, col_done = st.columns(2)

    with col_all:
        if st.button("▶ 生成所有层的 Canvas", type="primary"):
            for layer in layers:
                fname = generate_layer_canvas(vault_path, layer, matrix)
                if fname not in generated:
                    generated.append(fname)
            overview_fname = generate_overview_canvas(
                vault_path, layers, scope.get("research_direction", "")
            )
            if overview_fname not in generated:
                generated.append(overview_fname)
            payload["canvas_files"] = generated
            save_checkpoint(CHECKPOINT, {"status": "completed", "payload": payload})
            _auto_commit("M6: 生成知识图谱 Canvas 文件")
            st.success(f"已生成 {len(layers)} 个层 Canvas + 全逻辑链总览图！")
            st.rerun()

    with col_done:
        if generated and cp.get("status") != "completed":
            if st.button("✔ 标记完成", type="secondary"):
                payload["canvas_files"] = generated
                save_checkpoint(CHECKPOINT, {"status": "completed", "payload": payload})
                _auto_commit("M6: 知识图谱生成完成")
                st.rerun()

    if generated:
        st.subheader("已生成文件")
        for fname in generated:
            fpath = os.path.join(vault_path, fname)
            exists_now = os.path.isfile(fpath)
            icon = "✅" if exists_now else "❓"
            st.markdown(f"{icon} `{fname}`")

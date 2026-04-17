import json
import os
import subprocess

import streamlit as st

from utils.api_clients import load_config, call_llm
from utils.checkpoint import load_checkpoint, save_checkpoint
from utils.obsidian_writer import write_report_doc

CHECKPOINT = "checkpoints/m5_reports.json"
SCOPE_FILE = "checkpoints/scope_definition.json"
MATRIX_FILE = "checkpoints/m4_evidence_matrix.json"


def _load_scope():
    if not os.path.exists(SCOPE_FILE):
        return {}
    with open(SCOPE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _load_prompt(name):
    path = os.path.join("prompts", f"{name}.txt")
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def _read_file(path):
    if not os.path.isfile(path):
        return ""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def _auto_commit(message):
    config = load_config()
    if not config.get("git", {}).get("auto_commit", False):
        return
    try:
        subprocess.run(["git", "add", "-A"], capture_output=True)
        subprocess.run(["git", "commit", "-m", message], capture_output=True)
    except Exception:
        pass


def render_m5():
    st.header("M5 · 生成报告（Step 6）")

    cp_m4 = load_checkpoint("checkpoints/m4_evidence.json")
    if cp_m4.get("status") != "completed":
        st.warning("请先完成 M4 证据提取并标记完成。")
        return

    scope = _load_scope()
    config = load_config()
    vault_path = config["paths"]["vault"]
    layers = scope.get("layers", [])
    cp = load_checkpoint(CHECKPOINT)
    payload = cp.get("payload", {"layers_done": [], "full_report_done": False})

    if cp.get("status") == "completed":
        st.success("✅ 所有报告已生成。")

    # ── 各层评估报告 ──
    st.subheader("各层逻辑评估报告")

    for layer in layers:
        layer_id = layer.get("id", "")
        layer_name = layer.get("name", "")
        report_file = f"{layer_id}_评估报告.md"
        report_path = os.path.join(vault_path, "报告", report_file)
        is_done = layer_id in payload.get("layers_done", [])

        with st.expander(f"{layer_id}: {layer_name}  {'✅' if is_done else '⏳'}", expanded=not is_done):
            if st.button(f"生成 {layer_id} 评估报告", key=f"gen_{layer_id}", type="primary"):
                layer_doc_path = os.path.join(vault_path, "逻辑链", f"{layer_id}_{layer_name}.md")
                layer_doc = _read_file(layer_doc_path)
                if not layer_doc:
                    st.error(f"找不到逻辑链文档：{layer_id}_{layer_name}.md")
                else:
                    with st.spinner(f"正在生成 {layer_id} 报告…"):
                        prompt = _load_prompt("layer_report").format(layer_doc_content=layer_doc)
                        report_body = call_llm("reasoning", prompt)
                        full_content = f"# {layer_id}: {layer_name} — 逻辑评估报告\n\n{report_body}"
                        write_report_doc(vault_path, report_file, full_content)
                        if layer_id not in payload.setdefault("layers_done", []):
                            payload["layers_done"].append(layer_id)
                        save_checkpoint(CHECKPOINT, {"status": "in_progress", "payload": payload})
                        _auto_commit(f"M5: 生成 {layer_id} 评估报告")
                    st.success(f"{layer_id} 报告已生成！")
                    st.rerun()

            if is_done and os.path.isfile(report_path):
                st.markdown(_read_file(report_path))

    st.divider()

    # ── 全逻辑链报告 ──
    st.subheader("全逻辑链报告")
    full_done = payload.get("full_report_done", False)
    full_report_path = os.path.join(vault_path, "报告", "全逻辑链报告.md")
    all_layers_done = all(l.get("id") in payload.get("layers_done", []) for l in layers)

    if not all_layers_done:
        missing = [l["id"] for l in layers if l["id"] not in payload.get("layers_done", [])]
        st.info(f"请先生成所有层的评估报告。待生成：{', '.join(missing)}")
    else:
        if not full_done:
            if st.button("生成全逻辑链报告", type="primary"):
                summaries_parts = []
                for layer in layers:
                    lid = layer.get("id", "")
                    lname = layer.get("name", "")
                    rpath = os.path.join(vault_path, "报告", f"{lid}_评估报告.md")
                    content = _read_file(rpath)
                    summaries_parts.append(f"## {lid}: {lname}\n{content[:2000]}")
                layer_summaries = "\n\n".join(summaries_parts)

                with st.spinner("正在生成全逻辑链报告…"):
                    prompt = _load_prompt("full_report").format(
                        research_direction=scope.get("research_direction", ""),
                        layer_summaries=layer_summaries,
                    )
                    report_body = call_llm("reasoning", prompt)
                    write_report_doc(vault_path, "全逻辑链报告.md", f"# 全逻辑链报告\n\n{report_body}")
                    payload["full_report_done"] = True
                    save_checkpoint(CHECKPOINT, {"status": "completed", "payload": payload})
                    _auto_commit("M5: 生成全逻辑链报告")
                st.success("全逻辑链报告已生成！")
                st.rerun()
        else:
            st.success("✅ 全逻辑链报告已生成。")
            if os.path.isfile(full_report_path):
                with st.expander("查看全逻辑链报告", expanded=True):
                    st.markdown(_read_file(full_report_path))

            if st.button("重新生成全逻辑链报告"):
                payload["full_report_done"] = False
                save_checkpoint(CHECKPOINT, {"status": "in_progress", "payload": payload})
                st.rerun()

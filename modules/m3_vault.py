import json
import os
import subprocess

import streamlit as st

from utils.api_clients import load_config
from utils.checkpoint import load_checkpoint, save_checkpoint
from utils.obsidian_writer import write_layer_doc, write_material_doc, write_overview

CHECKPOINT = "checkpoints/m3_vault.json"
SCOPE_FILE = "checkpoints/scope_definition.json"
METADATA_FILE = "checkpoints/metadata.json"


def _load_scope() -> dict:
    if not os.path.exists(SCOPE_FILE):
        return {}
    with open(SCOPE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _load_metadata() -> dict:
    if not os.path.exists(METADATA_FILE):
        return {"papers": []}
    with open(METADATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _build_file_plan(vault_path: str, scope: dict, papers: list) -> list[dict]:
    """Return list of {path, label} for the files to be created."""
    plan = []
    plan.append({"path": os.path.join(vault_path, "00_工作流总览.md"), "label": "00_工作流总览.md"})

    layer_dir = os.path.join(vault_path, "逻辑链")
    for layer in scope.get("layers", []):
        fname = f"{layer.get('id', '')}_{layer.get('name', '')}.md"
        plan.append({"path": os.path.join(layer_dir, fname), "label": f"逻辑链/{fname}"})

    materials_dir = os.path.join(vault_path, "素材文档")
    for paper in papers:
        pid = paper.get("id", "unknown")
        plan.append({"path": os.path.join(materials_dir, f"{pid}.md"), "label": f"素材文档/{pid}.md"})

    plan.append({"path": os.path.join(vault_path, "报告", ".gitkeep"), "label": "报告/（空目录）"})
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


def render_m3():
    st.header("M3 · 建立 Vault 骨架（Step 4）")

    cp_m25 = load_checkpoint("checkpoints/m2_5_metadata.json")
    if cp_m25.get("status") != "confirmed":
        st.warning("请先完成 M2.5 元数据提取与确认。")
        return

    scope = _load_scope()
    if not scope:
        st.error("未找到 scope_definition.json。")
        return

    config = load_config()
    vault_path = config["paths"]["vault"]
    meta = _load_metadata()
    papers = [p for p in meta.get("papers", []) if p.get("confirmed")]

    plan = _build_file_plan(vault_path, scope, papers)

    st.subheader("即将生成的文件结构")
    st.text(f"Vault 根目录：{vault_path}")
    for item in plan:
        exists = os.path.isfile(item["path"])
        icon = "✅" if exists else "➕"
        st.markdown(f"`{icon}` `{item['label']}`")

    st.divider()
    cp = load_checkpoint(CHECKPOINT)
    if cp.get("status") == "completed":
        st.success("✅ Vault 骨架已生成。如逻辑链有更新，点击下方按钮重新生成（已有内容保留）。")

    if st.button("🗂 生成 Vault 骨架", type="primary"):
        # Write overview
        write_overview(vault_path, scope)

        # Write layer docs (preserve existing content by skipping existing files)
        for layer in scope.get("layers", []):
            layer_id = layer.get("id", "")
            layer_name = layer.get("name", "")
            dest = os.path.join(vault_path, "逻辑链", f"{layer_id}_{layer_name}.md")
            if not os.path.isfile(dest):
                write_layer_doc(vault_path, layer)
            else:
                # Only add new aspects that don't already exist in the file
                _append_new_aspects(dest, layer)

        # Write material docs
        for paper in papers:
            pid = paper.get("id", "unknown")
            dest = os.path.join(vault_path, "素材文档", f"{pid}.md")
            if not os.path.isfile(dest):
                write_material_doc(vault_path, paper)

        # Create reports dir
        reports_dir = os.path.join(vault_path, "报告")
        os.makedirs(reports_dir, exist_ok=True)
        gitkeep = os.path.join(reports_dir, ".gitkeep")
        if not os.path.isfile(gitkeep):
            open(gitkeep, "w").close()

        save_checkpoint(CHECKPOINT, {
            "status": "completed",
            "payload": {"vault_path": vault_path, "layers": len(scope.get("layers", [])), "papers": len(papers)},
        })
        _auto_commit("M3: 建立 Vault 骨架")
        st.success("Vault 骨架已生成！")
        st.rerun()


def _append_new_aspects(dest: str, layer: dict) -> None:
    """Append sections for aspects not yet present in the layer doc."""
    try:
        with open(dest, "r", encoding="utf-8") as f:
            existing = f.read()
    except Exception:
        return

    letters = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    additions = []
    for j, asp in enumerate(layer.get("aspects", [])):
        letter = letters[j] if j < len(letters) else str(j)
        asp_name = asp.get("name", "")
        if f"方面 {letter}:" not in existing and f"方面 {letter}：" not in existing:
            claim = asp.get("claim", "")
            additions.append(f"""
## 方面 {letter}: {asp_name}
**待证命题：** {claim}

### 支持证据
（第五步填充）

### 反对/矛盾证据
（第五步填充）

### 证据充分性评估
（第六步填充）""")

    if additions:
        with open(dest, "a", encoding="utf-8") as f:
            f.write("\n".join(additions) + "\n")

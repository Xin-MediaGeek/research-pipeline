import json
import os
import subprocess
import sys

import streamlit as st

from utils.api_clients import load_config
from utils.checkpoint import load_checkpoint, save_checkpoint

CHECKPOINT = "checkpoints/m2_placement.json"
SCOPE_FILE = "checkpoints/scope_definition.json"
METADATA_FILE = "checkpoints/metadata.json"

SUPPORTED_EXTENSIONS = {".pdf", ".md", ".txt", ".docx"}
UNSUPPORTED_NOTE = "（不支持自动提取）"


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


def _save_metadata(meta: dict) -> None:
    os.makedirs("checkpoints", exist_ok=True)
    with open(METADATA_FILE, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)


def _scan_directory(dir_path: str) -> list[dict]:
    """Scan a directory and return file info list."""
    files = []
    if not os.path.isdir(dir_path):
        return files
    for fname in sorted(os.listdir(dir_path)):
        fpath = os.path.join(dir_path, fname)
        if not os.path.isfile(fpath):
            continue
        ext = os.path.splitext(fname)[1].lower()
        supported = ext in SUPPORTED_EXTENSIONS
        files.append({
            "filename": fname,
            "path": fpath,
            "ext": ext,
            "supported": supported,
        })
    return files


def _asp_dir_path(box_root: str, layer: dict, asp: dict, letter: str) -> str:
    layer_id = layer.get("id", "")
    layer_name = layer.get("name", "")
    asp_name = asp.get("name", "")
    return os.path.join(box_root, f"{layer_id}_{layer_name}", f"{letter}_{asp_name}")


def _make_paper_id(filename: str) -> str:
    base = os.path.splitext(filename)[0]
    return base.replace(" ", "_")


def _paper_exists_in_metadata(meta: dict, path: str) -> bool:
    return any(p.get("local_path") == path or p.get("global_path") == path for p in meta.get("papers", []))


def render_m2():
    st.header("M2 · 放置素材 + 检查单（Step 3）")

    cp_m1 = load_checkpoint("checkpoints/m1_materials_box.json")
    if cp_m1.get("status") != "completed":
        st.warning("请先完成 M1 建立素材箱。")
        return

    scope = _load_scope()
    if not scope:
        st.error("未找到 scope_definition.json。")
        return

    config = load_config()
    box_root = config["paths"]["materials_box"]
    global_materials = config["paths"].get("global_materials", "")
    letters = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")

    cp = load_checkpoint(CHECKPOINT)
    meta = _load_metadata()
    confirmed_aspects = cp.get("payload", {}).get("confirmed_aspects", {})

    all_confirmed = False

    # ── 每层 expander ──
    total_aspects = 0
    confirmed_count = 0

    for layer in scope.get("layers", []):
        layer_id = layer.get("id", "")
        layer_name = layer.get("name", "")
        aspects = layer.get("aspects", [])

        with st.expander(f"**{layer_id}：{layer_name}**", expanded=True):
            for j, asp in enumerate(aspects):
                letter = letters[j] if j < len(letters) else str(j)
                asp_id = asp.get("id", f"{layer_id}-{letter}")
                asp_name = asp.get("name", "")
                claim = asp.get("claim", "")
                asp_dir = _asp_dir_path(box_root, layer, asp, letter)

                total_aspects += 1
                st.markdown(f"### 方面 {letter}：{asp_name}")
                st.caption(f"待证命题：{claim}")

                col_refresh, col_open, _ = st.columns([1, 1, 4])
                with col_refresh:
                    refresh_key = f"refresh_{layer_id}_{asp_id}"
                    st.button("🔄 刷新扫描", key=refresh_key)
                with col_open:
                    if st.button("📂 打开文件夹", key=f"open_{layer_id}_{asp_id}"):
                        abs_dir = os.path.abspath(asp_dir)
                        os.makedirs(abs_dir, exist_ok=True)
                        if sys.platform == "win32":
                            subprocess.Popen(["explorer", abs_dir])
                        elif sys.platform == "darwin":
                            subprocess.Popen(["open", abs_dir])
                        else:
                            subprocess.Popen(["xdg-open", abs_dir])

                files = _scan_directory(asp_dir)
                if files:
                    for fi in files:
                        label = fi["filename"] + ("" if fi["supported"] else f" {UNSUPPORTED_NOTE}")
                        st.markdown(f"- `{label}`")
                else:
                    st.info("目录为空，请将素材文件放入对应目录后刷新。")

                # ── 从全局素材库引用 ──
                if global_materials:
                    with st.container():
                        st.markdown("**从全局素材库引用**")
                        ref_key = f"ref_{layer_id}_{asp_id}"
                        ref_path = st.text_input(
                            "输入全局素材库中的文件绝对路径",
                            key=ref_key,
                            placeholder="C:/GlobalMaterials/Smith_2022.pdf",
                        )
                        if st.button("引用此文件", key=f"add_ref_{layer_id}_{asp_id}"):
                            if ref_path and os.path.isfile(ref_path):
                                fname = os.path.basename(ref_path)
                                rel_local = os.path.join(
                                    asp_dir, fname
                                ).replace("\\", "/")
                                if not _paper_exists_in_metadata(meta, ref_path):
                                    meta["papers"].append({
                                        "id": _make_paper_id(fname),
                                        "filename": fname,
                                        "global_path": ref_path.replace("\\", "/"),
                                        "local_path": rel_local,
                                        "use_path_ref": True,
                                        "title": "",
                                        "authors": [],
                                        "year": None,
                                        "doi": "",
                                        "source": "",
                                        "confirmed": False,
                                    })
                                    _save_metadata(meta)
                                    st.success(f"已引用 {fname}")
                                else:
                                    st.warning("该文件已存在于素材列表中。")
                            else:
                                st.error("文件路径无效或文件不存在。")

                # ── 确认复选框 ──
                is_confirmed = confirmed_aspects.get(asp_id, False)
                new_confirmed = st.checkbox(
                    "✅ 已确认此方面的素材放置",
                    value=is_confirmed,
                    key=f"confirm_{layer_id}_{asp_id}",
                )
                confirmed_aspects[asp_id] = new_confirmed
                if new_confirmed:
                    confirmed_count += 1

                # Register local files in metadata
                for fi in files:
                    if fi["supported"]:
                        local_rel = os.path.relpath(fi["path"], ".").replace("\\", "/")
                        if not _paper_exists_in_metadata(meta, local_rel):
                            meta["papers"].append({
                                "id": _make_paper_id(fi["filename"]),
                                "filename": fi["filename"],
                                "global_path": "",
                                "local_path": local_rel,
                                "use_path_ref": False,
                                "title": "",
                                "authors": [],
                                "year": None,
                                "doi": "",
                                "source": "",
                                "confirmed": False,
                            })

    _save_metadata(meta)

    st.divider()
    all_confirmed = total_aspects > 0 and confirmed_count == total_aspects
    st.caption(f"已确认 {confirmed_count} / {total_aspects} 个方面")

    if cp.get("status") == "confirmed":
        st.success("✅ 素材放置已完成确认。")

    if st.button(
        "✔ 完成放置",
        type="primary",
        disabled=not all_confirmed,
    ):
        save_checkpoint(CHECKPOINT, {
            "status": "confirmed",
            "payload": {"confirmed_aspects": confirmed_aspects},
        })
        _write_checklist(scope, box_root, letters)
        st.success("素材放置已确认，checklist.md 已生成！")
        st.rerun()


def _write_checklist(scope: dict, box_root: str, letters: list) -> None:
    lines = ["# 素材放置检查单\n"]
    for layer in scope.get("layers", []):
        layer_id = layer.get("id", "")
        layer_name = layer.get("name", "")
        lines.append(f"\n## {layer_id}：{layer_name}\n")
        for j, asp in enumerate(layer.get("aspects", [])):
            letter = letters[j] if j < len(letters) else str(j)
            asp_name = asp.get("name", "")
            asp_dir = _asp_dir_path(box_root, layer, asp, letter)
            files = _scan_directory(asp_dir)
            lines.append(f"- [x] 方面 {letter}：{asp_name}（{len(files)} 个文件）\n")
    with open("checklist.md", "w", encoding="utf-8") as f:
        f.writelines(lines)

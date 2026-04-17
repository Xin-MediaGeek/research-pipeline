import json
import os
import re
import subprocess

import streamlit as st

from utils.api_clients import load_config, call_llm
from utils.checkpoint import load_checkpoint, save_checkpoint
from utils.obsidian_writer import (
    write_abstract_to_material_doc,
    write_evidence_to_layer_doc,
    write_evidence_to_material_doc,
)
from utils.pdf_extractor import extract_full_text

CHECKPOINT = "checkpoints/m4_evidence.json"
MATRIX_FILE = "checkpoints/m4_evidence_matrix.json"
SCOPE_FILE = "checkpoints/scope_definition.json"
METADATA_FILE = "checkpoints/metadata.json"


def _load_scope():
    if not os.path.exists(SCOPE_FILE):
        return {}
    with open(SCOPE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _load_metadata():
    if not os.path.exists(METADATA_FILE):
        return {"papers": []}
    with open(METADATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _load_matrix():
    if not os.path.exists(MATRIX_FILE):
        return {}
    with open(MATRIX_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_matrix(matrix):
    with open(MATRIX_FILE, "w", encoding="utf-8") as f:
        json.dump(matrix, f, ensure_ascii=False, indent=2)


def _load_prompt(name):
    path = os.path.join("prompts", f"{name}.txt")
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def _parse_json(text):
    text = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text.strip())
    return json.loads(text)


def _get_file_path(paper):
    return paper.get("global_path") if paper.get("use_path_ref") else paper.get("local_path", "")


def _get_abstract(paper):
    file_path = _get_file_path(paper)
    if not file_path or not os.path.isfile(file_path):
        return ""
    segments = extract_full_text(file_path)
    for seg in segments:
        if "abstract" in seg.get("section", "").lower():
            return seg["text"][:2000]
    return segments[0]["text"][:2000] if segments else ""


def _run_screening(paper, layer, matrix):
    paper_id = paper.get("id", "")
    layer_id = layer.get("id", "")
    cell = matrix.setdefault(paper_id, {}).setdefault(
        layer_id, {"screening": "pending", "extraction": {}, "human_corrections": {}}
    )

    abstract = _get_abstract(paper)
    if not abstract:
        cell["screening"] = "no"
        return

    claims_list = "\n".join(
        f"- 方面 {asp.get('id','').split('-')[-1]}: {asp.get('claim','')}"
        for asp in layer.get("aspects", [])
    )
    prompt = _load_prompt("abstract_screening").format(
        abstract=abstract,
        layer_name=layer.get("name", ""),
        claims_list=claims_list,
    )
    try:
        raw = call_llm("workhorse", prompt)
        result = _parse_json(raw)
        cell["screening"] = result.get("overall", "maybe")
    except Exception:
        cell["screening"] = "maybe"


def _run_extraction(paper, layer, vault_path, matrix):
    paper_id = paper.get("id", "")
    layer_id = layer.get("id", "")
    layer_name = layer.get("name", "")
    cell = matrix.setdefault(paper_id, {}).setdefault(
        layer_id, {"screening": "yes", "extraction": {}, "human_corrections": {}}
    )

    file_path = _get_file_path(paper)
    if not file_path or not os.path.isfile(file_path):
        cell["extraction"] = {"error": "文件不存在"}
        return

    segments = extract_full_text(file_path)
    if not segments:
        cell["extraction"] = {"error": "无法提取全文"}
        return

    # Write abstract to vault material doc
    for seg in segments:
        if "abstract" in seg.get("section", "").lower():
            write_abstract_to_material_doc(vault_path, paper_id, seg["text"][:2000])
            break

    sections_block = "\n\n".join(
        f"[{s['section']}]\n{s['text'][:3000]}" for s in segments[:8]
    )
    aspects_block = "\n".join(
        f"- 方面 {asp.get('id','').split('-')[-1]}（{asp.get('name','')}）：{asp.get('claim','')}"
        for asp in layer.get("aspects", [])
    )

    prompt = _load_prompt("evidence_extraction").format(
        layer_name=layer_name,
        aspects_block=aspects_block,
        sections_block=sections_block,
        doc_id=paper_id,
        layer_id=layer_id,
    )
    try:
        raw = call_llm("reasoning", prompt)
        result = _parse_json(raw)
        cell["extraction"] = result

        write_evidence_to_material_doc(vault_path, paper_id, layer_id, layer_name, result.get("aspects", []))
        for asp_ev in result.get("aspects", []):
            asp_letter = asp_ev.get("aspect_id", "")
            judgment = asp_ev.get("support_judgment", "not_addressed")
            score = asp_ev.get("initial_strength_score", 2)
            reasoning = asp_ev.get("reasoning", "")
            write_evidence_to_layer_doc(
                vault_path, layer_id, layer_name, asp_letter,
                asp_ev.get("aspect_name", ""), paper_id,
                paper.get("title", paper_id), judgment, score, reasoning,
            )
    except Exception as e:
        cell["extraction"] = {"error": str(e)}


def _auto_commit(message):
    config = load_config()
    if not config.get("git", {}).get("auto_commit", False):
        return
    try:
        subprocess.run(["git", "add", "-A"], capture_output=True)
        subprocess.run(["git", "commit", "-m", message], capture_output=True)
    except Exception:
        pass


def _cell_icon(cell):
    screening = cell.get("screening", "pending")
    if screening == "no":
        return "⊘"
    extraction = cell.get("extraction", {})
    if "error" in extraction:
        return "❌"
    if extraction.get("aspects"):
        return "✅"
    if screening in ("yes", "maybe"):
        return "🔄"
    return "⏳"


def render_m4():
    st.header("M4 · 证据提取（Step 5）")

    cp_m3 = load_checkpoint("checkpoints/m3_vault.json")
    if cp_m3.get("status") != "completed":
        st.warning("请先完成 M3 建立 Vault 骨架。")
        return

    scope = _load_scope()
    meta = _load_metadata()
    config = load_config()
    vault_path = config["paths"]["vault"]
    papers = [p for p in meta.get("papers", []) if p.get("confirmed")]
    layers = scope.get("layers", [])

    if not papers:
        st.warning("没有已确认的素材，请先完成 M2.5。")
        return

    matrix = _load_matrix()
    cp = load_checkpoint(CHECKPOINT)

    if cp.get("status") == "completed":
        st.success("✅ 证据提取已完成。可在下方重新运行单个格子。")

    # ── 矩阵状态总览 ──
    st.subheader("处理矩阵")
    legend_cols = st.columns(5)
    legend_cols[0].caption("✅ 已提取")
    legend_cols[1].caption("⊘ 预判跳过")
    legend_cols[2].caption("🔄 待提取")
    legend_cols[3].caption("⏳ 待预判")
    legend_cols[4].caption("❌ 出错")

    header_cols = st.columns([3] + [2] * len(layers))
    header_cols[0].markdown("**素材 ID**")
    for i, layer in enumerate(layers):
        header_cols[i + 1].markdown(f"**{layer.get('id', '')}**")

    for paper in papers:
        pid = paper.get("id", "")
        row_cols = st.columns([3] + [2] * len(layers))
        row_cols[0].markdown(f"`{pid}`")
        for i, layer in enumerate(layers):
            lid = layer.get("id", "")
            cell = matrix.get(pid, {}).get(lid, {})
            row_cols[i + 1].markdown(_cell_icon(cell))

    st.divider()

    # ── 批量操作 ──
    col_screen, col_extract, col_done = st.columns(3)

    with col_screen:
        if st.button("▶ 摘要预判（全部）", type="secondary"):
            total = len(papers) * len(layers)
            bar = st.progress(0, text="摘要预判中…")
            for idx, (paper, layer) in enumerate(
                (p, l) for p in papers for l in layers
            ):
                _run_screening(paper, layer, matrix)
                _save_matrix(matrix)
                bar.progress((idx + 1) / total, text=f"预判 {idx + 1}/{total}")
            st.rerun()

    with col_extract:
        if st.button("▶ 全文提取（预判通过）", type="primary"):
            eligible = [
                (p, l)
                for p in papers
                for l in layers
                if matrix.get(p["id"], {}).get(l["id"], {}).get("screening", "pending")
                in ("yes", "maybe")
                and not matrix.get(p["id"], {}).get(l["id"], {}).get("extraction", {}).get("aspects")
            ]
            if not eligible:
                st.info("没有待提取的格子（请先运行摘要预判）。")
            else:
                bar = st.progress(0, text="全文提取中…")
                for idx, (paper, layer) in enumerate(eligible):
                    _run_extraction(paper, layer, vault_path, matrix)
                    _save_matrix(matrix)
                    bar.progress((idx + 1) / len(eligible), text=f"提取 {idx + 1}/{len(eligible)}")
                _auto_commit("M4: 完成全文证据提取")
                st.rerun()

    with col_done:
        if st.button("✔ 标记提取完成", type="primary"):
            done_cells = sum(
                1
                for pid in matrix
                for lid in matrix[pid]
                if matrix[pid][lid].get("extraction", {}).get("aspects")
            )
            save_checkpoint(CHECKPOINT, {
                "status": "completed",
                "payload": {"total_papers": len(papers), "done_cells": done_cells},
            })
            _auto_commit("M4: 标记证据提取完成")
            st.rerun()

    st.divider()

    # ── 单格查看与评分修正 ──
    st.subheader("逐格查看与修正")
    sel_paper = st.selectbox("选择素材", [p["id"] for p in papers], key="m4_paper")
    sel_layer_label = st.selectbox(
        "选择逻辑链层",
        [f"{l['id']} {l['name']}" for l in layers],
        key="m4_layer",
    )
    sel_layer_id = sel_layer_label.split(" ")[0]
    sel_layer = next((l for l in layers if l["id"] == sel_layer_id), None)

    if sel_paper and sel_layer:
        cell = matrix.get(sel_paper, {}).get(sel_layer_id, {})
        st.markdown(f"**当前状态：** {_cell_icon(cell)}  筛选结果: `{cell.get('screening', 'pending')}`")

        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("重跑摘要预判", key="rescreen"):
                paper_obj = next((p for p in papers if p["id"] == sel_paper), None)
                if paper_obj:
                    _run_screening(paper_obj, sel_layer, matrix)
                    _save_matrix(matrix)
                    st.rerun()
        with col_b:
            if st.button("重跑全文提取", key="reextract"):
                paper_obj = next((p for p in papers if p["id"] == sel_paper), None)
                if paper_obj:
                    _run_extraction(paper_obj, sel_layer, vault_path, matrix)
                    _save_matrix(matrix)
                    st.rerun()

        extraction = cell.get("extraction", {})
        aspects_ev = extraction.get("aspects", [])

        if aspects_ev:
            st.markdown("**提取结果（可修正评分）：**")
            corrections = cell.get("human_corrections", {})
            changed = False
            for asp_ev in aspects_ev:
                asp_letter = asp_ev.get("aspect_id", "")
                asp_full_id = f"{sel_layer_id}-{asp_letter}"
                label = (
                    f"方面 {asp_letter}: {asp_ev.get('aspect_name', '')} "
                    f"— {asp_ev.get('support_judgment', '')}"
                )
                init_score = asp_ev.get("initial_strength_score", 2)
                current_score = corrections.get(asp_full_id, init_score)
                new_score = st.slider(label, 1, 6, current_score, key=f"score_{sel_paper}_{asp_full_id}")
                if new_score != current_score:
                    corrections[asp_full_id] = new_score
                    changed = True
                st.caption(f"理由：{asp_ev.get('reasoning', '')}")
                for q in asp_ev.get("evidence_quotes", []):
                    st.caption(f"> {q.get('original_text', '')[:200]}  [{q.get('section', '')}]")

            if changed:
                cell["human_corrections"] = corrections
                matrix.setdefault(sel_paper, {})[sel_layer_id] = cell
                _save_matrix(matrix)

        elif "error" in extraction:
            st.error(f"提取出错：{extraction['error']}")
        else:
            st.info("该格子尚未提取。")

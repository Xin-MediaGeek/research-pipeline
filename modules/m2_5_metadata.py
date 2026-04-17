import json
import os

import streamlit as st

from utils.checkpoint import load_checkpoint, save_checkpoint
from utils.pdf_extractor import extract_metadata

CHECKPOINT = "checkpoints/m2_5_metadata.json"
METADATA_FILE = "checkpoints/metadata.json"


def _load_metadata() -> dict:
    if not os.path.exists(METADATA_FILE):
        return {"papers": []}
    with open(METADATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_metadata(meta: dict) -> None:
    os.makedirs("checkpoints", exist_ok=True)
    with open(METADATA_FILE, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)


def _global_cache_path(global_materials: str, filename: str) -> str:
    return os.path.join(global_materials, "_extracted", f"{os.path.splitext(filename)[0]}_metadata.json")


def _run_extraction(paper: dict, global_materials: str) -> dict:
    """Extract metadata for one paper, using global cache if available."""
    filename = paper.get("filename", "")

    # Check global cache
    if global_materials and paper.get("use_path_ref"):
        cache_path = _global_cache_path(global_materials, filename)
        if os.path.isfile(cache_path):
            try:
                with open(cache_path, "r", encoding="utf-8") as f:
                    cached = json.load(f)
                paper.update(cached)
                return paper
            except Exception:
                pass

    # Determine file to extract from
    file_path = paper.get("global_path") if paper.get("use_path_ref") else paper.get("local_path", "")
    if not file_path or not os.path.isfile(file_path):
        return paper

    extracted = extract_metadata(file_path)
    for k, v in extracted.items():
        if v:  # Only overwrite if we got something
            paper[k] = v

    # Save to global cache
    if global_materials and paper.get("use_path_ref"):
        cache_path = _global_cache_path(global_materials, filename)
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        try:
            with open(cache_path, "w", encoding="utf-8") as f:
                json.dump(extracted, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    return paper


def render_m2_5():
    st.header("M2.5 · 元数据提取（Step 3.5）")

    cp_m2 = load_checkpoint("checkpoints/m2_placement.json")
    if cp_m2.get("status") != "confirmed":
        st.warning("请先完成 M2 放置素材。")
        return

    from utils.api_clients import load_config
    config = load_config()
    global_materials = config["paths"].get("global_materials", "")

    meta = _load_metadata()
    papers = meta.get("papers", [])

    if not papers:
        st.info("素材列表为空，请先在 M2 中确认素材放置。")
        return

    cp = load_checkpoint(CHECKPOINT)

    # Auto-extract unprocessed papers on first visit
    unprocessed = [p for p in papers if not p.get("title")]
    if unprocessed and cp.get("status") != "confirmed":
        with st.spinner(f"正在提取 {len(unprocessed)} 篇素材的元数据…"):
            for i, p in enumerate(papers):
                if not p.get("title"):
                    papers[i] = _run_extraction(p, global_materials)
        meta["papers"] = papers
        _save_metadata(meta)
        save_checkpoint(CHECKPOINT, {"status": "draft", "payload": {}})
        st.rerun()

    if cp.get("status") == "confirmed":
        st.success("✅ 元数据已全部确认。")

    # ── 可编辑表格 ──
    st.subheader("元数据列表（可直接编辑）")

    updated_papers = []
    for i, paper in enumerate(papers):
        with st.expander(
            f"{paper.get('id', f'paper_{i}')} — {paper.get('title', '（无标题）')}",
            expanded=not paper.get("confirmed", False),
        ):
            col1, col2 = st.columns(2)
            with col1:
                title = st.text_input("标题", value=paper.get("title", ""), key=f"title_{i}")
                authors_str = st.text_input(
                    "作者（逗号分隔）",
                    value=", ".join(paper.get("authors", [])),
                    key=f"authors_{i}",
                )
                year_val = paper.get("year")
                year = st.number_input(
                    "年份",
                    value=int(year_val) if year_val else 0,
                    step=1,
                    min_value=0,
                    max_value=2100,
                    key=f"year_{i}",
                )
            with col2:
                doi = st.text_input("DOI", value=paper.get("doi", ""), key=f"doi_{i}")
                source = st.text_input("来源", value=paper.get("source", ""), key=f"source_{i}")
                st.text_input(
                    "文件路径（只读）",
                    value=paper.get("global_path") if paper.get("use_path_ref") else paper.get("local_path", ""),
                    disabled=True,
                    key=f"path_{i}",
                )

            col_re, col_confirm, _ = st.columns([1, 2, 3])
            with col_re:
                if st.button("重新提取", key=f"reextract_{i}"):
                    papers[i] = _run_extraction(paper, global_materials)
                    _save_metadata(meta)
                    st.rerun()
            with col_confirm:
                confirmed = st.checkbox("✅ 已确认", value=paper.get("confirmed", False), key=f"confirmed_{i}")

            paper_updated = dict(paper)
            paper_updated["title"] = title
            paper_updated["authors"] = [a.strip() for a in authors_str.split(",") if a.strip()]
            paper_updated["year"] = year if year else None
            paper_updated["doi"] = doi
            paper_updated["source"] = source
            paper_updated["confirmed"] = confirmed
            updated_papers.append(paper_updated)

    meta["papers"] = updated_papers
    _save_metadata(meta)

    st.divider()
    all_confirmed = all(p.get("confirmed", False) for p in updated_papers) and len(updated_papers) > 0
    st.caption(f"已确认 {sum(1 for p in updated_papers if p.get('confirmed'))} / {len(updated_papers)} 篇")

    if st.button("✔ 确认所有元数据", type="primary", disabled=not all_confirmed):
        save_checkpoint(CHECKPOINT, {"status": "confirmed", "payload": {"total": len(updated_papers)}})
        st.success("元数据已全部确认！")
        st.rerun()

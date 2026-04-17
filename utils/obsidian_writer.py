import os
import re as _re


def write_overview(vault_path: str, scope: dict) -> None:
    """Write 00_工作流总览.md from scope definition."""
    os.makedirs(vault_path, exist_ok=True)
    layers = scope.get("layers", [])
    layer_lines = "\n".join(
        f"- [[{layer.get('id', '')}_{layer['name']}]] — {layer.get('description', '')}"
        for layer in layers
    )
    content = f"""# {scope.get('research_direction', '')}

## 研究方向描述
{scope.get('description', '')}

## 逻辑链结构
{layer_lines}

## 当前进度
Step 1–4 完成（Vault 骨架已建立）
"""
    _write(os.path.join(vault_path, "00_工作流总览.md"), content)


def write_layer_doc(vault_path: str, layer: dict) -> None:
    """Write 逻辑链/层N_[名称].md for a single layer."""
    layer_dir = os.path.join(vault_path, "逻辑链")
    os.makedirs(layer_dir, exist_ok=True)

    layer_id = layer.get("id", "")
    layer_name = layer.get("name", "")
    aspects = layer.get("aspects", [])

    aspect_sections = []
    for asp in aspects:
        raw_id = asp.get("id", "")
        letter = raw_id.split("-")[-1] if "-" in raw_id else raw_id
        asp_name = asp.get("name", "")
        claim = asp.get("claim", "")
        aspect_sections.append(f"""## 方面 {letter}: {asp_name}
**待证命题：** {claim}

### 支持证据
（第五步填充）

### 反对/矛盾证据
（第五步填充）

### 证据充分性评估
（第六步填充）""")

    content = f"# {layer_id}: {layer_name}\n\n" + "\n\n".join(aspect_sections) + "\n"
    filename = f"{layer_id}_{layer_name}.md"
    _write(os.path.join(layer_dir, filename), content)


def write_material_doc(vault_path: str, paper: dict) -> None:
    """Write 素材文档/[id].md for a single paper."""
    materials_dir = os.path.join(vault_path, "素材文档")
    os.makedirs(materials_dir, exist_ok=True)

    paper_id = paper.get("id", "unknown")
    title = paper.get("title", "")
    authors = paper.get("authors", [])
    year = paper.get("year", "")
    doi = paper.get("doi", "")
    source = paper.get("source", "")
    local_path = paper.get("local_path", "")
    global_path = paper.get("global_path", "")
    file_ref = global_path if paper.get("use_path_ref") else local_path

    authors_str = ", ".join(authors) if authors else ""
    content = f"""# {title}

## 元数据
- 作者: {authors_str}
- 年份: {year}
- DOI: {doi}
- 来源: {source}
- 原始文件: {file_ref}

## 摘要
（第五步填充）

## 证据提取结果
（第五步填充）
"""
    _write(os.path.join(materials_dir, f"{paper_id}.md"), content)


def write_abstract_to_material_doc(vault_path: str, paper_id: str, abstract: str) -> None:
    """Fill the abstract section in a material doc."""
    mat_path = os.path.join(vault_path, "素材文档", f"{paper_id}.md")
    if not os.path.isfile(mat_path):
        return
    with open(mat_path, "r", encoding="utf-8") as f:
        content = f.read()
    placeholder = "## 摘要\n（第五步填充）"
    if placeholder in content:
        content = content.replace(placeholder, f"## 摘要\n{abstract}")
        _write(mat_path, content)


def write_evidence_to_material_doc(
    vault_path: str, paper_id: str, layer_id: str, layer_name: str, aspects_evidence: list
) -> None:
    """Upsert the evidence section for one layer in a material doc."""
    mat_path = os.path.join(vault_path, "素材文档", f"{paper_id}.md")
    if not os.path.isfile(mat_path):
        return
    with open(mat_path, "r", encoding="utf-8") as f:
        content = f.read()

    section_header = f"### 对 {layer_id} 的支持情况"
    lines = [f"\n{section_header}"]
    for asp in aspects_evidence:
        asp_id = asp.get("aspect_id", "")
        asp_name = asp.get("aspect_name", "")
        claim = asp.get("claim", "")
        judgment = asp.get("support_judgment", "not_addressed")
        score = asp.get("human_score", asp.get("initial_strength_score", 2))
        reasoning = asp.get("reasoning", "")
        quotes = asp.get("evidence_quotes", [])
        if quotes:
            quote_lines = "\n".join(
                f'  - "{q.get("original_text", "")}" [{q.get("section", "")}]'
                for q in quotes
            )
        else:
            quote_lines = "  （无原文引用）"
        lines.append(
            f"\n#### 方面 {asp_id}: {asp_name}\n"
            f"- **待证命题**: {claim}\n"
            f"- **判定**: {judgment}\n"
            f"- **证据强度**: {score}\n"
            f"- **理由**: {reasoning}\n"
            f"**原文引用**:\n{quote_lines}"
        )

    new_block = "\n".join(lines) + "\n"

    if section_header in content:
        pattern = _re.compile(
            _re.escape(section_header) + r".*?(?=\n### |\Z)", _re.DOTALL
        )
        content = pattern.sub(new_block.strip(), content)
    elif "## 证据提取结果\n（第五步填充）" in content:
        content = content.replace(
            "## 证据提取结果\n（第五步填充）", "## 证据提取结果" + new_block
        )
    elif "## 证据提取结果" in content:
        content = content.rstrip() + "\n" + new_block
    else:
        content = content.rstrip() + "\n\n## 证据提取结果" + new_block

    _write(mat_path, content)


def write_evidence_to_layer_doc(
    vault_path: str,
    layer_id: str,
    layer_name: str,
    aspect_letter: str,
    aspect_name: str,
    paper_id: str,
    paper_title: str,
    judgment: str,
    score: int,
    reasoning: str,
) -> None:
    """Append/update an evidence entry in a layer doc for one aspect."""
    layer_path = os.path.join(vault_path, "逻辑链", f"{layer_id}_{layer_name}.md")
    if not os.path.isfile(layer_path):
        return
    with open(layer_path, "r", encoding="utf-8") as f:
        content = f.read()

    link = f"[[{paper_id}]]"
    entry = f"- {link} — {judgment}（强度:{score}）— {reasoning}\n"
    section_key = "### 反对/矛盾证据" if judgment == "contradictory" else "### 支持证据"

    asp_pattern = _re.compile(
        rf"(## 方面 {_re.escape(aspect_letter)}[^\n]*\n.*?{_re.escape(section_key)}\n)(.*?)(?=\n### |\n## |\Z)",
        _re.DOTALL,
    )
    match = asp_pattern.search(content)
    if match:
        header = match.group(1)
        existing = match.group(2)
        if link not in existing:
            placeholder = "（第五步填充）\n"
            if placeholder in existing:
                new_entries = existing.replace(placeholder, entry)
            else:
                new_entries = existing.rstrip("\n") + "\n" + entry
            content = content[: match.start()] + header + new_entries + content[match.end() :]
    else:
        content = content.rstrip() + f"\n\n{section_key}\n{entry}"

    _write(layer_path, content)


def write_report_doc(vault_path: str, filename: str, content: str) -> None:
    """Write a report markdown file to vault/报告/."""
    reports_dir = os.path.join(vault_path, "报告")
    os.makedirs(reports_dir, exist_ok=True)
    _write(os.path.join(reports_dir, filename), content)


def _write(path: str, content: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

import os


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


def _write(path: str, content: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

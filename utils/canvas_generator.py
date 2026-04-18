import json
import math
import os
import re
import uuid

# ── Layout constants ──────────────────────────────────────────────────────────
CANVAS_PAD = 60
LAYER_H = 80
ASP_W = 300
ASP_H_MIN = 110
PAPER_W = 280
PAPER_H_MIN = 80
ASP_GAP = 60
PAPER_GAP = 20
LAYER_TO_ASP = 100
ASP_TO_PAPER = 80
PAPER_AREA_X_OFFSET = 80   # papers sit to the right of the aspect columns
CHARS_PER_LINE_CN = 16     # estimated Chinese chars per line at given width

# ── Obsidian Canvas color codes ───────────────────────────────────────────────
JUDGMENT_COLORS = {
    "direct_support": "1",      # green
    "indirect_support": "4",    # blue
    "neutral": "5",             # purple
    "not_addressed": None,
    "contradictory": "2",       # red
}

JUDGMENT_LABELS = {
    "direct_support": "直接支持",
    "indirect_support": "间接支持",
    "neutral": "中立",
    "contradictory": "矛盾",
}

CONFIDENCE_COLORS = {
    "充分论证": "1",       # green
    "基本论证": "3",       # yellow
    "论证不足": "2",       # red
    "待评估": "6",         # gray
}


def _uid() -> str:
    return uuid.uuid4().hex[:16]


def _text_height(text: str, width: int, line_height: int = 22, padding: int = 28) -> int:
    """Estimate node height from text content to prevent Obsidian overflow."""
    chars_per_line = max(1, width // 9)
    lines = 0
    for paragraph in text.split("\n"):
        lines += max(1, math.ceil(len(paragraph) / chars_per_line)) if paragraph.strip() else 1
    return max(80, lines * line_height + padding)


# ── Per-layer Canvas ──────────────────────────────────────────────────────────

def generate_layer_canvas(vault_path: str, layer: dict, evidence_matrix: dict) -> str:
    """Generate a .canvas file with deduplicated paper nodes shared across aspects.

    Layout:
        [Layer title — full width]
            |
        [Aspect A]  [Aspect B]  [Aspect C]  ...    |  [Paper 1]
                                                    |  [Paper 2]
                                                    |  [Paper 3]
    Edges carry color (judgment type) and a label (strength score).
    One paper node per unique paper_id; multiple colored edges to aspects.
    """
    layer_id = layer.get("id", "")
    layer_name = layer.get("name", "")
    aspects = layer.get("aspects", [])
    letters = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")

    nodes = []
    edges = []

    num_aspects = max(len(aspects), 1)
    col_w = ASP_W + ASP_GAP
    asp_area_w = num_aspects * col_w - ASP_GAP
    canvas_w = max(900, asp_area_w + PAPER_AREA_X_OFFSET + PAPER_W + CANVAS_PAD * 2)

    # ── Layer title node ──────────────────────────────────────────────────────
    layer_node_id = _uid()
    layer_text = f"## {layer_id}：{layer_name}"
    nodes.append({
        "id": layer_node_id,
        "type": "text",
        "x": CANVAS_PAD,
        "y": CANVAS_PAD,
        "width": canvas_w - CANVAS_PAD * 2,
        "height": LAYER_H,
        "text": layer_text,
    })

    asp_y = CANVAS_PAD + LAYER_H + LAYER_TO_ASP

    # ── Collect evidence per aspect, build paper → {aspect: (judgment, score)} ──
    # paper_evidence[paper_id][letter] = (judgment, score, short_label)
    paper_evidence: dict[str, dict[str, tuple]] = {}

    asp_node_ids: dict[str, str] = {}  # letter → node_id

    for j, asp in enumerate(aspects):
        letter = letters[j] if j < len(letters) else str(j)
        asp_name = asp.get("name", "")
        claim = asp.get("claim", "")
        asp_text = f"**方面 {letter}：{asp_name}**\n{claim}"
        asp_x = CANVAS_PAD + j * col_w

        asp_node_id = _uid()
        asp_node_ids[letter] = asp_node_id
        asp_h = _text_height(asp_text, ASP_W)
        nodes.append({
            "id": asp_node_id,
            "type": "text",
            "x": asp_x,
            "y": asp_y,
            "width": ASP_W,
            "height": max(ASP_H_MIN, asp_h),
            "text": asp_text,
        })

        # Edge: layer → aspect
        edges.append({
            "id": _uid(),
            "fromNode": layer_node_id,
            "toNode": asp_node_id,
            "fromSide": "bottom",
            "toSide": "top",
        })

        # Gather papers for this aspect
        for paper_id, paper_data in evidence_matrix.items():
            layer_data = paper_data.get(layer_id, {})
            extraction = layer_data.get("extraction", {})
            matched = next(
                (ev for ev in extraction.get("aspects", []) if ev.get("aspect_id") == letter),
                None,
            )
            if matched is None:
                continue
            judgment = matched.get("support_judgment", "not_addressed")
            if judgment == "not_addressed":
                continue
            asp_full = f"{layer_id}-{letter}"
            score = layer_data.get("human_corrections", {}).get(
                asp_full, matched.get("initial_strength_score", 2)
            )
            if paper_id not in paper_evidence:
                paper_evidence[paper_id] = {}
            paper_evidence[paper_id][letter] = (judgment, score)

    # ── Paper nodes (one per unique paper) in right column ───────────────────
    paper_x = CANVAS_PAD + asp_area_w + PAPER_AREA_X_OFFSET
    paper_y_start = asp_y
    paper_y = paper_y_start

    for paper_id, asp_map in paper_evidence.items():
        # Build node text: paper link + each aspect's judgment summary
        asp_lines = []
        for letter, (judgment, score) in sorted(asp_map.items()):
            label = JUDGMENT_LABELS.get(judgment, judgment)
            asp_lines.append(f"  {letter}: {label} 强度{score}")
        paper_text = f"[[{paper_id}]]\n" + "\n".join(asp_lines)

        paper_h = max(PAPER_H_MIN, _text_height(paper_text, PAPER_W))
        paper_node_id = _uid()

        # Color by strongest judgment (direct > indirect > neutral > contradictory)
        priority = ["direct_support", "indirect_support", "neutral", "contradictory"]
        judgments_present = [j for j, _ in asp_map.values()]
        dominant = next((j for j in priority if j in judgments_present), None)
        color = JUDGMENT_COLORS.get(dominant)

        paper_node = {
            "id": paper_node_id,
            "type": "text",
            "x": paper_x,
            "y": paper_y,
            "width": PAPER_W,
            "height": paper_h,
            "text": paper_text,
        }
        if color:
            paper_node["color"] = color
        nodes.append(paper_node)

        # Edges: aspect → paper (one per aspect, colored by judgment)
        for letter, (judgment, score) in asp_map.items():
            edge_color = JUDGMENT_COLORS.get(judgment)
            edge = {
                "id": _uid(),
                "fromNode": asp_node_ids[letter],
                "toNode": paper_node_id,
                "fromSide": "right",
                "toSide": "left",
                "label": f"强度{score}",
            }
            if edge_color:
                edge["color"] = edge_color
            edges.append(edge)

        paper_y += paper_h + PAPER_GAP

    # ── Placeholder if no papers for entire layer ─────────────────────────────
    if not paper_evidence:
        nodes.append({
            "id": _uid(),
            "type": "text",
            "x": paper_x,
            "y": asp_y,
            "width": PAPER_W,
            "height": PAPER_H_MIN,
            "text": "（暂无相关证据）",
        })

    canvas_json = {"nodes": nodes, "edges": edges}
    filename = f"知识图谱_{layer_id}_{layer_name}.canvas"
    dest = os.path.join(vault_path, filename)
    os.makedirs(vault_path, exist_ok=True)
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(canvas_json, f, ensure_ascii=False, indent=2)
    return filename


# ── Cross-layer overview Canvas ───────────────────────────────────────────────

def _parse_confidence(report_text: str) -> tuple[str, str]:
    """Extract confidence label and color from a layer report markdown."""
    patterns = [
        (r"充分论证", "充分论证", "1"),
        (r"基本论证", "基本论证", "3"),
        (r"论证不充分|论证不足|建议暂缓", "论证不足", "2"),
    ]
    for pattern, label, color in patterns:
        if re.search(pattern, report_text):
            return label, color
    return "待评估", "6"


def generate_overview_canvas(
    vault_path: str,
    layers: list,
    research_direction: str,
) -> str:
    """Generate 全逻辑链总览.canvas — vertical chain of layer nodes with confidence colors.

    Reads each layer's report from vault/报告/ to extract confidence rating.
    Layers are connected top-to-bottom showing logical dependency.
    A final conclusion node summarizes the research direction.
    """
    nodes = []
    edges = []

    NODE_W = 440
    NODE_GAP = 60
    x = 100
    y = 60

    prev_node_id = None

    for layer in layers:
        layer_id = layer.get("id", "")
        layer_name = layer.get("name", "")

        # Try to read the layer report for confidence rating
        report_path = os.path.join(vault_path, "报告", f"{layer_id}_评估报告.md")
        if os.path.isfile(report_path):
            with open(report_path, "r", encoding="utf-8") as f:
                report_text = f.read()
            confidence_label, color = _parse_confidence(report_text)
        else:
            confidence_label, color = "待评估", "6"

        node_text = f"## {layer_id}：{layer_name}\n\n**论证状态：{confidence_label}**"
        node_h = max(100, _text_height(node_text, NODE_W))

        node_id = _uid()
        node = {
            "id": node_id,
            "type": "text",
            "x": x,
            "y": y,
            "width": NODE_W,
            "height": node_h,
            "text": node_text,
            "color": color,
        }
        nodes.append(node)

        if prev_node_id:
            edges.append({
                "id": _uid(),
                "fromNode": prev_node_id,
                "toNode": node_id,
                "fromSide": "bottom",
                "toSide": "top",
                "label": "论证支撑",
            })

        prev_node_id = node_id
        y += node_h + NODE_GAP

    # ── Conclusion node ───────────────────────────────────────────────────────
    if layers:
        conclusion_text = f"## 研究必要性结论\n\n**研究方向：** {research_direction}\n\n详见《全逻辑链报告》"
        conclusion_h = max(120, _text_height(conclusion_text, NODE_W))
        conclusion_id = _uid()
        nodes.append({
            "id": conclusion_id,
            "type": "text",
            "x": x,
            "y": y,
            "width": NODE_W,
            "height": conclusion_h,
            "text": conclusion_text,
        })
        if prev_node_id:
            edges.append({
                "id": _uid(),
                "fromNode": prev_node_id,
                "toNode": conclusion_id,
                "fromSide": "bottom",
                "toSide": "top",
                "label": "综合论证",
            })

    canvas_json = {"nodes": nodes, "edges": edges}
    filename = "全逻辑链总览.canvas"
    dest = os.path.join(vault_path, filename)
    os.makedirs(vault_path, exist_ok=True)
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(canvas_json, f, ensure_ascii=False, indent=2)
    return filename

import json
import math
import os
import re
import uuid

# ── Layout constants ──────────────────────────────────────────────────────────
CANVAS_PAD = 80
LAYER_H = 90
ASP_W = 320
ASP_H_MIN = 100
PAPER_W = 300
PAPER_H_MIN = 70
COL_GAP = 60       # horizontal gap between aspect columns
PAPER_GAP = 14     # vertical gap between paper nodes
LAYER_TO_ASP = 90
ASP_TO_PAPER = 60

# Judgment type ordering: higher index = lower priority
JUDGMENT_PRIORITY = ["direct_support", "indirect_support", "neutral", "contradictory"]

JUDGMENT_COLORS = {
    "direct_support": "1",      # green
    "indirect_support": "4",    # blue
    "neutral": "5",             # purple
    "contradictory": "2",       # red
}

JUDGMENT_LABELS = {
    "direct_support": "✅ 直接支持",
    "indirect_support": "🔵 间接支持",
    "neutral": "⚪ 中立",
    "contradictory": "❌ 矛盾",
}

CONFIDENCE_COLORS = {
    "充分论证": "1",
    "基本论证": "3",
    "论证不足": "2",
    "待评估": "6",
}


def _uid() -> str:
    return uuid.uuid4().hex[:16]


def _text_height(text: str, width: int, line_height: int = 22, padding: int = 32) -> int:
    """Estimate node height to prevent Obsidian text overflow."""
    chars_per_line = max(1, width // 9)
    lines = 0
    for para in text.split("\n"):
        lines += max(1, math.ceil(len(para) / chars_per_line)) if para.strip() else 1
    return max(70, lines * line_height + padding)


def _primary_aspect(asp_map: dict) -> str | None:
    """Return the letter of the primary (best) aspect for a paper."""
    best_letter = None
    best_priority = 999
    best_score = -1
    for letter, (judgment, score) in asp_map.items():
        priority = JUDGMENT_PRIORITY.index(judgment) if judgment in JUDGMENT_PRIORITY else 999
        if priority < best_priority or (priority == best_priority and score > best_score):
            best_priority = priority
            best_score = score
            best_letter = letter
    return best_letter


def _paper_display(paper_id: str) -> str:
    """Format paper filename as a readable display name."""
    name = paper_id.replace("_", " ").replace("-", "·")
    return name[:55] + "…" if len(name) > 55 else name


# ── Per-layer Canvas ──────────────────────────────────────────────────────────

def generate_layer_canvas(vault_path: str, layer: dict, evidence_matrix: dict) -> str:
    """Generate a layer .canvas file.

    Layout strategy:
    - Layer title node spans full width at top.
    - Aspect nodes sit in a row below the title.
    - Paper nodes are placed BELOW the aspect they primarily support.
    - Edges are vertical (aspect → paper below it): zero crossing lines.
    - Multi-aspect papers: positioned under primary aspect; secondary relationships
      shown as text inside the node and as short colored edges from sibling aspects.
    """
    layer_id = layer.get("id", "")
    layer_name = layer.get("name", "")
    aspects = layer.get("aspects", [])
    letters = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")

    nodes: list[dict] = []
    edges: list[dict] = []

    col_w = ASP_W + COL_GAP
    num_asp = max(len(aspects), 1)
    canvas_w = max(900, num_asp * col_w - COL_GAP + CANVAS_PAD * 2)

    # ── Layer title ───────────────────────────────────────────────────────────
    layer_node_id = _uid()
    nodes.append({
        "id": layer_node_id,
        "type": "text",
        "x": CANVAS_PAD,
        "y": CANVAS_PAD,
        "width": canvas_w - CANVAS_PAD * 2,
        "height": LAYER_H,
        "text": f"## {layer_id}：{layer_name}",
    })

    asp_y = CANVAS_PAD + LAYER_H + LAYER_TO_ASP

    # ── Collect evidence: paper_evidence[paper_id][letter] = (judgment, score) ─
    paper_evidence: dict[str, dict[str, tuple]] = {}
    for paper_id, paper_data in evidence_matrix.items():
        layer_data = paper_data.get(layer_id, {})
        for ev in layer_data.get("extraction", {}).get("aspects", []):
            letter = ev.get("aspect_id", "")
            judgment = ev.get("support_judgment", "not_addressed")
            if judgment == "not_addressed" or not letter:
                continue
            asp_full = f"{layer_id}-{letter}"
            score = layer_data.get("human_corrections", {}).get(
                asp_full, ev.get("initial_strength_score", 2)
            )
            paper_evidence.setdefault(paper_id, {})[letter] = (judgment, score)

    # ── Group papers by primary aspect ────────────────────────────────────────
    valid_letters = {letters[j] for j in range(len(aspects)) if j < len(letters)}
    papers_by_asp: dict[str, list] = {l: [] for l in valid_letters}
    for paper_id, asp_map in paper_evidence.items():
        # Filter to aspects that exist in this layer
        filtered = {l: v for l, v in asp_map.items() if l in valid_letters}
        if not filtered:
            continue
        primary = _primary_aspect(filtered)
        if primary:
            papers_by_asp[primary].append((paper_id, filtered))

    # ── Build aspect nodes and paper nodes ────────────────────────────────────
    asp_node_ids: dict[str, str] = {}
    # Collect paper placements for secondary edge pass
    placed_papers: list[tuple[str, str, dict, str]] = []  # (node_id, paper_id, asp_map, primary_letter)

    for j, asp in enumerate(aspects):
        letter = letters[j] if j < len(letters) else str(j)
        asp_name = asp.get("name", "")
        claim = asp.get("claim", "")
        claim_display = claim[:90] + "…" if len(claim) > 90 else claim
        asp_x = CANVAS_PAD + j * col_w

        asp_text = f"**方面 {letter}：{asp_name}**\n\n{claim_display}"
        asp_h = max(ASP_H_MIN, _text_height(asp_text, ASP_W))

        asp_node_id = _uid()
        asp_node_ids[letter] = asp_node_id
        nodes.append({
            "id": asp_node_id,
            "type": "text",
            "x": asp_x,
            "y": asp_y,
            "width": ASP_W,
            "height": asp_h,
            "text": asp_text,
        })

        # Layer → aspect (top-level structure edge)
        edges.append({
            "id": _uid(),
            "fromNode": layer_node_id,
            "toNode": asp_node_id,
            "fromSide": "bottom",
            "toSide": "top",
        })

        # ── Paper nodes below this aspect ─────────────────────────────────────
        paper_y = asp_y + asp_h + ASP_TO_PAPER
        asp_papers = papers_by_asp.get(letter, [])

        if not asp_papers:
            nodes.append({
                "id": _uid(),
                "type": "text",
                "x": asp_x + (ASP_W - PAPER_W) // 2,
                "y": paper_y,
                "width": PAPER_W,
                "height": PAPER_H_MIN,
                "text": "（暂无相关证据）",
                "color": "6",
            })
            continue

        for paper_id, asp_map in asp_papers:
            primary_judgment, primary_score = asp_map[letter]
            primary_label = JUDGMENT_LABELS.get(primary_judgment, "")
            primary_color = JUDGMENT_COLORS.get(primary_judgment)

            # Node text: wikilink with readable alias, then primary judgment
            display = _paper_display(paper_id)
            lines = [
                f"[[{paper_id}|{display}]]",
                f"{primary_label}  强度 {primary_score}",
            ]
            # Secondary aspect summary (if any)
            secondaries = {l: v for l, v in asp_map.items() if l != letter}
            if secondaries:
                lines.append("─────")
                for sl, (sj, ss) in sorted(secondaries.items()):
                    lines.append(f"方面{sl}: {JUDGMENT_LABELS.get(sj, sj)}  强度{ss}")

            paper_text = "\n".join(lines)
            paper_h = max(PAPER_H_MIN, _text_height(paper_text, PAPER_W))
            paper_x = asp_x + (ASP_W - PAPER_W) // 2

            paper_node_id = _uid()
            paper_node = {
                "id": paper_node_id,
                "type": "text",
                "x": paper_x,
                "y": paper_y,
                "width": PAPER_W,
                "height": paper_h,
                "text": paper_text,
            }
            if primary_color:
                paper_node["color"] = primary_color
            nodes.append(paper_node)

            # Primary edge: aspect → paper (vertical, bold)
            primary_edge = {
                "id": _uid(),
                "fromNode": asp_node_id,
                "toNode": paper_node_id,
                "fromSide": "bottom",
                "toSide": "top",
            }
            if primary_color:
                primary_edge["color"] = primary_color
            edges.append(primary_edge)

            placed_papers.append((paper_node_id, paper_id, asp_map, letter))
            paper_y += paper_h + PAPER_GAP

    # ── Secondary edges (sibling aspect → paper, cross-column) ───────────────
    # These are shorter than the original layout since papers are distributed.
    for paper_node_id, paper_id, asp_map, primary_letter in placed_papers:
        for other_letter, (judgment, score) in asp_map.items():
            if other_letter == primary_letter:
                continue
            if other_letter not in asp_node_ids:
                continue
            sec_color = JUDGMENT_COLORS.get(judgment)
            sec_edge = {
                "id": _uid(),
                "fromNode": asp_node_ids[other_letter],
                "toNode": paper_node_id,
                "fromSide": "bottom",
                "toSide": "top",
            }
            if sec_color:
                sec_edge["color"] = sec_color
            edges.append(sec_edge)

    canvas_json = {"nodes": nodes, "edges": edges}
    filename = f"知识图谱_{layer_id}_{layer_name}.canvas"
    dest = os.path.join(vault_path, filename)
    os.makedirs(vault_path, exist_ok=True)
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(canvas_json, f, ensure_ascii=False, indent=2)
    return filename


# ── Cross-layer overview Canvas ───────────────────────────────────────────────

def _parse_confidence(report_text: str) -> tuple[str, str]:
    """Extract confidence label and canvas color from a layer report markdown."""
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
    """Generate 全逻辑链总览.canvas — vertical chain linking all logic layers.

    Each layer node shows its confidence rating (read from M5 report).
    Layers are connected top-to-bottom showing logical dependency.
    """
    nodes: list[dict] = []
    edges: list[dict] = []

    NODE_W = 460
    NODE_GAP = 60
    x = 100
    y = 80
    prev_node_id = None

    for layer in layers:
        layer_id = layer.get("id", "")
        layer_name = layer.get("name", "")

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
        nodes.append({
            "id": node_id,
            "type": "text",
            "x": x,
            "y": y,
            "width": NODE_W,
            "height": node_h,
            "text": node_text,
            "color": color,
        })

        if prev_node_id:
            edges.append({
                "id": _uid(),
                "fromNode": prev_node_id,
                "toNode": node_id,
                "fromSide": "bottom",
                "toSide": "top",
            })

        prev_node_id = node_id
        y += node_h + NODE_GAP

    # Conclusion node
    if layers and prev_node_id:
        conclusion_text = (
            f"## 研究必要性结论\n\n"
            f"**研究方向：** {research_direction}\n\n"
            f"详见《全逻辑链报告》"
        )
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
        edges.append({
            "id": _uid(),
            "fromNode": prev_node_id,
            "toNode": conclusion_id,
            "fromSide": "bottom",
            "toSide": "top",
        })

    canvas_json = {"nodes": nodes, "edges": edges}
    filename = "全逻辑链总览.canvas"
    dest = os.path.join(vault_path, filename)
    os.makedirs(vault_path, exist_ok=True)
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(canvas_json, f, ensure_ascii=False, indent=2)
    return filename

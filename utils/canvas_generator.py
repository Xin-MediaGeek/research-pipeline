import json
import os
import uuid

# Layout
CANVAS_PAD = 60
LAYER_H = 80
ASP_W = 280
ASP_H = 110
PAPER_W = 240
PAPER_H = 70
ASP_GAP = 50
PAPER_GAP = 15
LAYER_TO_ASP = 90
ASP_TO_PAPER = 60

JUDGMENT_COLORS = {
    "direct_support": "1",      # green
    "indirect_support": "4",    # blue
    "neutral": "5",             # purple
    "not_addressed": None,
    "contradictory": "2",       # red
}

JUDGMENT_ICONS = {
    "direct_support": "✅",
    "indirect_support": "🔵",
    "neutral": "⚪",
    "not_addressed": "—",
    "contradictory": "❌",
}


def _uid() -> str:
    return uuid.uuid4().hex[:16]


def generate_layer_canvas(vault_path: str, layer: dict, evidence_matrix: dict) -> str:
    """Generate a .canvas file with a tree layout: Layer → Aspects → Papers."""
    layer_id = layer.get("id", "")
    layer_name = layer.get("name", "")
    aspects = layer.get("aspects", [])
    letters = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")

    nodes = []
    edges = []

    num_aspects = max(len(aspects), 1)
    col_w = ASP_W + ASP_GAP
    canvas_w = max(800, num_aspects * col_w - ASP_GAP + CANVAS_PAD * 2)

    # ── Layer title node (top center) ──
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

    for j, asp in enumerate(aspects):
        letter = letters[j] if j < len(letters) else str(j)
        asp_name = asp.get("name", "")
        claim = asp.get("claim", "")
        claim_short = claim[:55] + ("…" if len(claim) > 55 else "")
        asp_x = CANVAS_PAD + j * col_w

        # Aspect node
        asp_node_id = _uid()
        nodes.append({
            "id": asp_node_id,
            "type": "text",
            "x": asp_x,
            "y": asp_y,
            "width": ASP_W,
            "height": ASP_H,
            "text": f"**方面 {letter}：{asp_name}**\n{claim_short}",
        })

        # Edge: layer → aspect
        edges.append({
            "id": _uid(),
            "fromNode": layer_node_id,
            "toNode": asp_node_id,
            "fromSide": "bottom",
            "toSide": "top",
        })

        # Paper nodes below this aspect
        paper_y = asp_y + ASP_H + ASP_TO_PAPER

        for paper_id, layer_data in evidence_matrix.items():
            layer_result = layer_data.get(layer_id, {})
            extraction = layer_result.get("extraction", {})
            if not extraction or "aspects" not in extraction:
                continue

            matched_ev = next(
                (ev for ev in extraction["aspects"] if ev.get("aspect_id") == letter),
                None,
            )
            if matched_ev is None:
                continue

            judgment = matched_ev.get("support_judgment", "not_addressed")
            if judgment == "not_addressed":
                continue  # omit irrelevant papers to keep graph clean

            asp_full_id = f"{layer_id}-{letter}"
            score = layer_result.get("human_corrections", {}).get(
                asp_full_id, matched_ev.get("initial_strength_score", 2)
            )
            color = JUDGMENT_COLORS.get(judgment)
            icon = JUDGMENT_ICONS.get(judgment, "—")

            short_id = paper_id[:28] + ("…" if len(paper_id) > 28 else "")
            paper_node_id = _uid()
            paper_node = {
                "id": paper_node_id,
                "type": "text",
                "x": asp_x,
                "y": paper_y,
                "width": PAPER_W,
                "height": PAPER_H,
                "text": f"[[{paper_id}]]\n{icon} 强度 {score}",
            }
            if color:
                paper_node["color"] = color
            nodes.append(paper_node)

            edge = {
                "id": _uid(),
                "fromNode": asp_node_id,
                "toNode": paper_node_id,
                "fromSide": "bottom",
                "toSide": "top",
            }
            if color:
                edge["color"] = color
            edges.append(edge)

            paper_y += PAPER_H + PAPER_GAP

        # If no papers found for this aspect, add placeholder
        if not any(
            next((ev for ev in layer_data.get(layer_id, {}).get("extraction", {}).get("aspects", [])
                  if ev.get("aspect_id") == letter and ev.get("support_judgment") != "not_addressed"), None)
            for layer_data in evidence_matrix.values()
        ):
            nodes.append({
                "id": _uid(),
                "type": "text",
                "x": asp_x,
                "y": asp_y + ASP_H + ASP_TO_PAPER,
                "width": PAPER_W,
                "height": PAPER_H,
                "text": "（暂无相关证据）",
            })

    canvas_json = {"nodes": nodes, "edges": edges}
    filename = f"知识图谱_{layer_id}_{layer_name}.canvas"
    dest = os.path.join(vault_path, filename)
    os.makedirs(vault_path, exist_ok=True)
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(canvas_json, f, ensure_ascii=False, indent=2)
    return filename

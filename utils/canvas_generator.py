import json
import os
import uuid

CARD_W, CARD_H = 320, 100
LABEL_H = 60
GROUP_PAD = 40
CARD_GAP = 20
GROUP_GAP = 50

JUDGMENT_COLORS = {
    "direct_support": "1",      # green
    "indirect_support": "4",    # blue
    "neutral": "5",             # purple
    "not_addressed": None,
    "contradictory": "2",       # red
}


def _uid() -> str:
    return uuid.uuid4().hex[:16]


def generate_layer_canvas(vault_path: str, layer: dict, evidence_matrix: dict) -> str:
    """Generate a .canvas JSON file for one layer. Returns the canvas filename."""
    layer_id = layer.get("id", "")
    layer_name = layer.get("name", "")
    aspects = layer.get("aspects", [])
    letters = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")

    nodes = []
    edges = []
    y_cursor = GROUP_PAD

    for j, asp in enumerate(aspects):
        letter = letters[j] if j < len(letters) else str(j)
        asp_name = asp.get("name", "")
        claim = asp.get("claim", "")

        # Collect evidence cards for this aspect
        cards = []
        for paper_id, layer_data in evidence_matrix.items():
            layer_result = layer_data.get(layer_id, {})
            extraction = layer_result.get("extraction", {})
            if not extraction or "aspects" not in extraction:
                continue
            for asp_ev in extraction["aspects"]:
                if asp_ev.get("aspect_id") != letter:
                    continue
                judgment = asp_ev.get("support_judgment", "not_addressed")
                asp_full_id = f"{layer_id}-{letter}"
                score = layer_result.get("human_corrections", {}).get(
                    asp_full_id, asp_ev.get("initial_strength_score", 2)
                )
                reasoning = asp_ev.get("reasoning", "")[:100]
                cards.append({"paper_id": paper_id, "judgment": judgment, "score": score, "reasoning": reasoning})

        card_rows = len(cards) if cards else 1
        group_h = GROUP_PAD + card_rows * (CARD_H + LABEL_H + CARD_GAP) + GROUP_PAD
        group_w = CARD_W + GROUP_PAD * 2

        group_id = _uid()
        nodes.append({
            "id": group_id,
            "type": "group",
            "x": GROUP_PAD,
            "y": y_cursor,
            "width": group_w,
            "height": group_h,
            "label": f"方面 {letter}: {asp_name}\n{claim}",
        })

        card_x = GROUP_PAD + GROUP_PAD
        card_y = y_cursor + GROUP_PAD

        if not cards:
            nodes.append({
                "id": _uid(),
                "type": "text",
                "x": card_x,
                "y": card_y,
                "width": CARD_W,
                "height": CARD_H,
                "text": "（暂无证据）",
            })
        else:
            for card in cards:
                color = JUDGMENT_COLORS.get(card["judgment"])
                mat_file = f"素材文档/{card['paper_id']}.md"
                file_node = {
                    "id": _uid(),
                    "type": "file",
                    "file": mat_file,
                    "x": card_x,
                    "y": card_y,
                    "width": CARD_W,
                    "height": CARD_H,
                }
                if color:
                    file_node["color"] = color
                nodes.append(file_node)

                label_text = f"[强度:{card['score']}] {card['judgment']} — {card['reasoning']}"
                nodes.append({
                    "id": _uid(),
                    "type": "text",
                    "x": card_x,
                    "y": card_y + CARD_H + 4,
                    "width": CARD_W,
                    "height": LABEL_H,
                    "text": label_text,
                })

                card_y += CARD_H + LABEL_H + CARD_GAP

        y_cursor += group_h + GROUP_GAP

    canvas_json = {"nodes": nodes, "edges": edges}
    filename = f"知识图谱_{layer_id}_{layer_name}.canvas"
    dest = os.path.join(vault_path, filename)
    os.makedirs(vault_path, exist_ok=True)
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(canvas_json, f, ensure_ascii=False, indent=2)
    return filename

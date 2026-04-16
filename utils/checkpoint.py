import json
import os
from datetime import datetime

DEFAULT_STATE = {
    "status": "pending",
    "timestamp": None,
    "payload": {}
}


def load_checkpoint(filepath: str) -> dict:
    if not os.path.exists(filepath):
        return DEFAULT_STATE.copy()
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def save_checkpoint(filepath: str, data: dict) -> None:
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    data["timestamp"] = datetime.now().isoformat()
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

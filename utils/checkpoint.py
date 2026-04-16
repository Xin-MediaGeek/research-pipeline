import json
import os
import shutil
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


def rollback_checkpoint(filepath: str) -> None:
    data = load_checkpoint(filepath)
    archive_dir = os.path.join(os.path.dirname(filepath), "archive")
    os.makedirs(archive_dir, exist_ok=True)

    filename = os.path.basename(filepath)
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    archive_path = os.path.join(archive_dir, f"{ts}_{filename}")
    shutil.copy2(filepath, archive_path)

    data["status"] = "rolled_back"
    save_checkpoint(filepath, data)


def get_pipeline_status(checkpoints_dir: str) -> list:
    if not os.path.isdir(checkpoints_dir):
        return []

    summary = []
    for fname in sorted(os.listdir(checkpoints_dir)):
        if not fname.endswith(".json"):
            continue
        fpath = os.path.join(checkpoints_dir, fname)
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                data = json.load(f)
            status = data.get("status", "unknown")
        except Exception:
            status = "unreadable"
        summary.append({"file": fname, "status": status})
    return summary

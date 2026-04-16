import os
from utils.api_clients import load_config


def ensure_vault_structure():
    config = load_config()
    vault_path = config["paths"]["vault"]

    subdirs = ["逻辑链", "文献", "报告"]
    for subdir in subdirs:
        os.makedirs(os.path.join(vault_path, subdir), exist_ok=True)


def write_markdown(filepath: str, content: str):
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)

import difflib
from utils.api_clients import load_config


def deduplicate(papers: list) -> list:
    config = load_config()
    threshold = config["dedup"]["title_similarity_threshold"]

    seen_dois = {}
    seen_titles = []
    result = []

    for paper in papers:
        doi = (paper.get("doi") or "").strip().lower()
        title = (paper.get("title") or "").strip().lower()

        # DOI exact match dedup
        if doi:
            if doi in seen_dois:
                continue
            seen_dois[doi] = True

        # Title similarity dedup
        is_duplicate = False
        for existing_title in seen_titles:
            ratio = difflib.SequenceMatcher(None, title, existing_title).ratio()
            if ratio >= threshold:
                is_duplicate = True
                break

        if is_duplicate:
            continue

        seen_titles.append(title)
        result.append(paper)

    return result

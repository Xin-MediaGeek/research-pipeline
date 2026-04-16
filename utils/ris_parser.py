import rispy


def parse_ris_file(filepath: str) -> list:
    """Parse a RIS file and return a list of normalised paper dicts."""
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        entries = rispy.load(f)

    results = []
    for record in entries:
        # Title: rispy maps TI → "title", T1 → "primary_title"
        title = record.get("title") or record.get("primary_title") or ""

        # Authors: rispy maps AU → "authors" (list)
        authors = record.get("authors") or []
        if isinstance(authors, str):
            authors = [authors]

        # Year: rispy maps PY → "year" (string like "2023" or "2023/01/15")
        year_raw = record.get("year")
        year = None
        if year_raw:
            try:
                year = int(str(year_raw).strip()[:4])
            except (ValueError, TypeError):
                pass

        # DOI: rispy maps DO → "doi"
        doi = record.get("doi") or None

        # Abstract: rispy maps AB → "abstract"
        abstract = record.get("abstract") or ""

        # Source label: T2 (secondary_title, usually journal/conference) or SN (issn)
        journal = (
            record.get("secondary_title")
            or record.get("alternate_title1")
            or record.get("issn")
            or ""
        )
        source = f"RIS Import: {journal}" if journal else "RIS Import"

        results.append({
            "title": title,
            "authors": list(authors),
            "year": year,
            "doi": doi,
            "abstract": abstract,
            "source": source,
            "paperId": None,
        })

    return results

import os
import re


def extract_metadata(file_path: str) -> dict:
    """Extract metadata from a single file. Returns {title, authors, year, doi, source}."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        return _extract_pdf(file_path)
    elif ext in (".md", ".txt"):
        return _extract_text(file_path)
    elif ext == ".docx":
        return _extract_docx(file_path)
    return _empty_metadata()


def extract_full_text(file_path: str) -> list:
    """Phase 2: full-text extraction + segmentation."""
    raise NotImplementedError("全文提取在第二阶段实现")


def _empty_metadata() -> dict:
    return {"title": "", "authors": [], "year": None, "doi": "", "source": ""}


def _extract_pdf(file_path: str) -> dict:
    try:
        import fitz  # PyMuPDF
    except ImportError:
        return _empty_metadata()

    meta = _empty_metadata()
    try:
        doc = fitz.open(file_path)
        info = doc.metadata or {}

        meta["title"] = (info.get("title") or "").strip()
        raw_author = (info.get("author") or "").strip()
        if raw_author:
            meta["authors"] = [a.strip() for a in re.split(r"[;,]", raw_author) if a.strip()]

        # Fallback: parse first page text
        if not meta["title"] and doc.page_count > 0:
            page_text = doc[0].get_text()[:3000]
            lines = [l.strip() for l in page_text.splitlines() if l.strip()]
            if lines:
                meta["title"] = lines[0]
            if not meta["authors"]:
                meta["authors"] = _heuristic_authors(lines[1:10])

        # Extract year from filename or text
        if not meta["year"]:
            meta["year"] = _extract_year(file_path + " " + (doc.metadata.get("creationDate") or ""))

        doc.close()
    except Exception:
        pass
    return meta


def _extract_text(file_path: str) -> dict:
    meta = _empty_metadata()
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read(3000)

        # Try YAML front matter
        fm_match = re.match(r"^---\s*\n(.*?)\n---", content, re.DOTALL)
        if fm_match:
            import yaml
            try:
                fm = yaml.safe_load(fm_match.group(1))
                meta["title"] = str(fm.get("title", "")).strip()
                authors_raw = fm.get("authors") or fm.get("author") or []
                if isinstance(authors_raw, str):
                    authors_raw = [authors_raw]
                meta["authors"] = [str(a).strip() for a in authors_raw if str(a).strip()]
                meta["year"] = fm.get("year")
                meta["doi"] = str(fm.get("doi", "")).strip()
                meta["source"] = str(fm.get("source", "")).strip()
                return meta
            except Exception:
                pass

        # Fallback: first heading line
        for line in content.splitlines():
            line = line.strip().lstrip("#").strip()
            if line:
                meta["title"] = line
                break
        meta["year"] = _extract_year(file_path)
    except Exception:
        pass
    return meta


def _extract_docx(file_path: str) -> dict:
    meta = _empty_metadata()
    try:
        from docx import Document
        doc = Document(file_path)
        props = doc.core_properties
        meta["title"] = (props.title or "").strip()
        raw_author = (props.author or "").strip()
        if raw_author:
            meta["authors"] = [a.strip() for a in re.split(r"[;,]", raw_author) if a.strip()]
        if props.created:
            meta["year"] = props.created.year
    except Exception:
        pass
    return meta


def _heuristic_authors(lines: list) -> list:
    """Guess author line from early page lines."""
    patterns = [r"著", r"et al", r"[A-Z][a-z]+,\s*[A-Z]", r"@"]
    for line in lines:
        if any(re.search(p, line) for p in patterns):
            return [a.strip() for a in re.split(r"[;,&]", line) if a.strip()]
    return []


def _extract_year(text: str) -> int | None:
    match = re.search(r"\b(19|20)\d{2}\b", text)
    return int(match.group()) if match else None

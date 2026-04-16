import concurrent.futures
import os
import threading
import time
import yaml
import requests
from dotenv import load_dotenv

_config_cache = None

# ---------------------------------------------------------------------------
# Semantic Scholar rate limiting
# ---------------------------------------------------------------------------
_ss_lock = threading.Lock()
_ss_last_call_time: float = 0.0


def load_config() -> dict:
    global _config_cache
    if _config_cache is None:
        config_path = os.path.join(os.path.dirname(__file__), "..", "config.yaml")
        with open(config_path, "r", encoding="utf-8") as f:
            _config_cache = yaml.safe_load(f)
    return _config_cache


def load_env():
    env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
    load_dotenv(dotenv_path=env_path)


def call_llm(config_key: str, prompt: str, system_prompt: str = None) -> str:
    load_env()
    config = load_config()
    model_cfg = config["models"][config_key]
    provider = model_cfg["provider"]

    last_error = None
    for attempt in range(3):
        try:
            if provider == "deepseek":
                return _call_openai_compat(model_cfg, prompt, system_prompt)
            elif provider == "anthropic":
                return _call_anthropic(model_cfg, prompt, system_prompt)
            else:
                raise ValueError(f"Unknown provider: {provider}")
        except Exception as e:
            last_error = e
            if attempt < 2:
                time.sleep(2)

    raise RuntimeError(f"LLM call failed after 3 attempts: {last_error}") from last_error


def _call_openai_compat(model_cfg: dict, prompt: str, system_prompt: str = None) -> str:
    from openai import OpenAI

    api_key = os.environ.get("DEEPSEEK_API_KEY")
    client = OpenAI(api_key=api_key, base_url=model_cfg["base_url"])

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    response = client.chat.completions.create(
        model=model_cfg["model"],
        messages=messages,
        max_tokens=model_cfg["max_tokens"],
        temperature=model_cfg["temperature"],
    )
    return response.choices[0].message.content


def _call_anthropic(model_cfg: dict, prompt: str, system_prompt: str = None) -> str:
    import anthropic

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    client = anthropic.Anthropic(api_key=api_key)

    kwargs = {
        "model": model_cfg["model"],
        "max_tokens": model_cfg["max_tokens"],
        "messages": [{"role": "user", "content": prompt}],
    }
    if system_prompt:
        kwargs["system"] = system_prompt

    response = client.messages.create(**kwargs)
    return response.content[0].text


def search_semantic_scholar(query_terms: list, max_results: int, year_range: tuple = None) -> list:
    """Search Semantic Scholar.

    Args:
        query_terms: list of keyword strings, joined with spaces for the query.
    """
    global _ss_last_call_time

    load_env()
    config = load_config()
    base_url = config["databases"]["semantic_scholar"]["base_url"]

    query = " ".join(query_terms)

    headers = {}
    api_key = os.environ.get("SEMANTIC_SCHOLAR_API_KEY")
    if api_key:
        headers["x-api-key"] = api_key
    min_interval = 0.1 if api_key else 1.2

    params = {
        "query": query,
        "limit": max_results,
        "fields": "title,authors,year,externalIds,abstract,paperId",
    }
    if year_range:
        params["year"] = f"{year_range[0]}-{year_range[1]}"

    response = None
    for attempt in range(3):
        # Enforce rate limit before each attempt
        with _ss_lock:
            now = time.time()
            wait = min_interval - (now - _ss_last_call_time)
            if wait > 0:
                time.sleep(wait)
            _ss_last_call_time = time.time()

        resp = requests.get(
            f"{base_url}/paper/search", params=params, headers=headers, timeout=30
        )
        if resp.status_code == 429 and attempt < 2:
            time.sleep(5)
            continue
        response = resp
        break

    response.raise_for_status()
    data = response.json()

    results = []
    for item in data.get("data", []):
        authors = [a.get("name", "") for a in item.get("authors", [])]
        doi = (item.get("externalIds") or {}).get("DOI")
        results.append({
            "title": item.get("title", ""),
            "authors": authors,
            "year": item.get("year"),
            "doi": doi,
            "abstract": item.get("abstract", ""),
            "source": "Semantic Scholar",
            "paperId": item.get("paperId"),
        })
    return results


def search_pubmed(query_terms: list, max_results: int, year_range: tuple = None) -> list:
    """Search PubMed E-utilities.

    Args:
        query_terms: list of keyword strings, joined with AND for the query.
    """
    load_env()
    config = load_config()
    base_url = config["databases"]["pubmed"]["base_url"]

    query = " AND ".join(query_terms)

    search_params = {
        "db": "pubmed",
        "term": query,
        "retmax": max_results,
        "retmode": "json",
    }
    if year_range:
        search_params["mindate"] = str(year_range[0])
        search_params["maxdate"] = str(year_range[1])
        search_params["datetype"] = "pdat"

    search_resp = requests.get(f"{base_url}/esearch.fcgi", params=search_params, timeout=30)
    search_resp.raise_for_status()
    id_list = search_resp.json().get("esearchresult", {}).get("idlist", [])

    if not id_list:
        return []

    fetch_params = {
        "db": "pubmed",
        "id": ",".join(id_list),
        "retmode": "xml",
        "rettype": "abstract",
    }
    fetch_resp = requests.get(f"{base_url}/efetch.fcgi", params=fetch_params, timeout=30)
    fetch_resp.raise_for_status()

    import xml.etree.ElementTree as ET
    root = ET.fromstring(fetch_resp.content)

    results = []
    for article in root.findall(".//PubmedArticle"):
        medline = article.find("MedlineCitation")
        article_node = medline.find("Article") if medline is not None else None

        title = ""
        if article_node is not None:
            title_node = article_node.find("ArticleTitle")
            title = "".join(title_node.itertext()) if title_node is not None else ""

        abstract = ""
        if article_node is not None:
            abstract_node = article_node.find("Abstract/AbstractText")
            abstract = "".join(abstract_node.itertext()) if abstract_node is not None else ""

        authors = []
        if article_node is not None:
            for author in article_node.findall("AuthorList/Author"):
                last = author.findtext("LastName", "")
                fore = author.findtext("ForeName", "")
                name = f"{fore} {last}".strip()
                if name:
                    authors.append(name)

        year = None
        pub_date = article_node.find("Journal/JournalIssue/PubDate") if article_node is not None else None
        if pub_date is not None:
            year_text = pub_date.findtext("Year")
            if year_text:
                year = int(year_text)

        doi = None
        for id_node in article.findall(".//ArticleId"):
            if id_node.get("IdType") == "doi":
                doi = id_node.text
                break

        results.append({
            "title": title,
            "authors": authors,
            "year": year,
            "doi": doi,
            "abstract": abstract,
            "source": "PubMed",
            "paperId": None,
        })
    return results


def search_all_databases(
    keyword_groups: list,
    max_results_per_db: int,
    year_range: tuple = None,
) -> tuple:
    """Concurrently search all enabled databases for every keyword group.

    Args:
        keyword_groups: list of keyword lists, e.g. [["VR", "cybersickness"], ...]
        max_results_per_db: max results per (database × keyword group) query
        year_range: optional (start_year, end_year) tuple

    Returns:
        (papers, search_log) where search_log is a list of
        {database, keyword_group, count, error} dicts.
    """
    load_env()
    config = load_config()
    db_cfg = config.get("databases", {})

    _DB_FNS = {
        "semantic_scholar": search_semantic_scholar,
        "pubmed": search_pubmed,
        "eric": search_eric,
    }

    # Build task list: (db_name, fn, query_terms_list)
    tasks = []
    for db_name, fn in _DB_FNS.items():
        if db_cfg.get(db_name, {}).get("enabled", False):
            for group in keyword_groups:
                tasks.append((db_name, fn, group))

    all_papers: list = []
    search_log: list = []

    def _run(task):
        db_name, fn, query_terms = task
        query_str = " ".join(query_terms)  # for logging only
        try:
            results = fn(query_terms, max_results_per_db, year_range)
            return db_name, query_str, results, None
        except Exception as exc:
            return db_name, query_str, [], str(exc)

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        futures = {executor.submit(_run, t): t for t in tasks}
        for future in concurrent.futures.as_completed(futures):
            db_name, query_str, results, error = future.result()
            search_log.append({
                "database": db_name,
                "keyword_group": query_str,
                "count": len(results),
                "error": error,
            })
            all_papers.extend(results)

    return all_papers, search_log


def search_eric(query_terms: list, max_results: int, year_range: tuple = None) -> list:
    """Search ERIC (Solr-based API).

    Args:
        query_terms: list of keyword strings, joined with AND for the query.
    """
    load_env()
    config = load_config()
    base_url = config["databases"]["eric"]["base_url"]

    query = " AND ".join(query_terms)

    params = {
        "search": query,
        "rows": max_results,
        "fl": "title,author,publicationdateyear,doi,description,id",
        "format": "json",
    }
    if year_range:
        params["fq"] = f"publicationdateyear:[{year_range[0]} TO {year_range[1]}]"

    response = requests.get(base_url, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()

    results = []
    for item in data.get("response", {}).get("docs", []):
        authors = item.get("author", [])
        if isinstance(authors, str):
            authors = [authors]
        year_raw = item.get("publicationdateyear")
        year = int(year_raw) if year_raw else None

        results.append({
            "title": item.get("title", ""),
            "authors": authors,
            "year": year,
            "doi": item.get("doi"),
            "abstract": item.get("description", ""),
            "source": "ERIC",
            "paperId": item.get("id"),
        })
    return results

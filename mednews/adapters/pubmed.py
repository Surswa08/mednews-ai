import re
import xml.etree.ElementTree as ET

import requests
from mednews.settings import settings

BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"


def _find_descendant(element: ET.Element, local_name: str) -> ET.Element | None:
    return next(
        (
            child
            for child in element.iter()
            if child.tag.rsplit("}", 1)[-1] == local_name
        ),
        None,
    )


def _text(element: ET.Element | None) -> str | None:
    if element is None:
        return None
    value = " ".join(part.strip() for part in element.itertext() if part.strip())
    return re.sub(r"\s+", " ", value).strip() or None


def fetch_pubmed(query: str = '(clinical trial[Publication Type] OR systematic review[Publication Type])',
                 limit: int | None = None) -> list[dict]:
    limit = limit or settings.max_items_per_source
    params = {"db": "pubmed", "term": query, "retmax": limit, "sort": "pub date", "retmode": "json"}
    if settings.ncbi_email: params["email"] = settings.ncbi_email
    if settings.ncbi_api_key: params["api_key"] = settings.ncbi_api_key
    r = requests.get(f"{BASE}/esearch.fcgi", params=params, timeout=30); r.raise_for_status()
    ids = r.json().get("esearchresult", {}).get("idlist", [])
    if not ids: return []
    params = {"db": "pubmed", "id": ",".join(ids), "retmode": "xml"}
    if settings.ncbi_email: params["email"] = settings.ncbi_email
    if settings.ncbi_api_key: params["api_key"] = settings.ncbi_api_key
    r = requests.get(f"{BASE}/efetch.fcgi", params=params, timeout=30); r.raise_for_status()
    root = ET.fromstring(r.content)
    out = []
    for item in root.iter():
        if item.tag.rsplit("}", 1)[-1] != "PubmedArticle":
            continue
        pmid = _text(_find_descendant(item, "PMID"))
        title = _text(_find_descendant(item, "ArticleTitle"))
        journal = _text(_find_descendant(item, "Title"))
        date = _text(_find_descendant(item, "PubDate"))
        abstract = _text(_find_descendant(item, "Abstract"))
        if not pmid or not title:
            continue
        out.append({
            "id": f"PMID:{pmid}",
            "title": title,
            "source": "PubMed",
            "source_url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
            "published_at": date,
            "content_type": journal or "Research paper",
            "abstract": abstract,
            "pmid": pmid,
            "peer_review_status": "published_record",
            "attribution": "Source: PubMed / NCBI"
        })
    return out

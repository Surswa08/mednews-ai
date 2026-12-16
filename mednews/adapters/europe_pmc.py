import requests
from tenacity import (
    retry,
    retry_if_exception,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

from mednews.settings import settings


TRANSIENT_STATUS_CODES = {408, 429, 500, 502, 503, 504}


def _is_transient_http_error(error: BaseException) -> bool:
    return (
        isinstance(error, requests.HTTPError)
        and error.response is not None
        and error.response.status_code in TRANSIENT_STATUS_CODES
    )


@retry(
    retry=(
        retry_if_exception_type((requests.ConnectionError, requests.Timeout))
        | retry_if_exception(_is_transient_http_error)
    ),
    wait=wait_exponential_jitter(initial=1, max=8),
    stop=stop_after_attempt(4),
    reraise=True,
)
def _get_search_results(params: dict) -> requests.Response:
    response = requests.get(
        "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
        params=params,
        timeout=30,
    )
    response.raise_for_status()
    return response


def fetch_europe_pmc(query: str = "OPEN_ACCESS:Y AND FIRST_PDATE:[2026-01-01 TO 2026-12-31]",
                     limit: int | None = None) -> list[dict]:
    limit = limit or settings.max_items_per_source
    params = {"query": query, "format": "json", "pageSize": limit, "sort": "FIRST_PDATE_D desc"}
    r = _get_search_results(params)
    out = []
    for x in r.json().get("resultList", {}).get("result", []):
        pmid, doi = x.get("pmid"), x.get("doi")
        ident = f"PMID:{pmid}" if pmid else (f"DOI:{doi}" if doi else f"EPMC:{x.get('id')}")
        out.append({
            "id": ident, "title": x.get("title") or "Untitled",
            "source": "Europe PMC",
            "source_url": f"https://europepmc.org/article/MED/{pmid}" if pmid else (f"https://doi.org/{doi}" if doi else f"https://europepmc.org/article/{x.get('source')}/{x.get('id')}"),
            "published_at": x.get("firstPublicationDate"),
            "abstract": x.get("abstractText"),
            "doi": doi, "pmid": pmid,
            "peer_review_status": "published_record",
            "licence": x.get("license"),
            "attribution": "Source: Europe PMC"
        })
    return out

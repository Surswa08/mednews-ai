import requests
from mednews.settings import settings

def fetch_openfda_recalls(limit: int | None = None) -> list[dict]:
    limit = limit or settings.max_items_per_source
    params = {"search": 'status:ongoing', "limit": min(limit, 100)}
    r = requests.get("https://api.fda.gov/drug/enforcement.json", params=params, timeout=30)
    if r.status_code == 404: return []
    r.raise_for_status()
    out = []
    for x in r.json().get("results", []):
        rid = x.get("recall_number") or x.get("event_id")
        out.append({
            "id": f"OPENFDA:{rid}", "title": x.get("product_description") or "FDA drug recall",
            "source": "openFDA", "source_url": "https://open.fda.gov/apis/drug/enforcement/",
            "published_at": x.get("report_date"),
            "content_type": "Drug recall / enforcement",
            "abstract": x.get("reason_for_recall"),
            "peer_review_status": "not_applicable",
            "attribution": "Source: US FDA openFDA"
        })
    return out

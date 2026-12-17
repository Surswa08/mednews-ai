import requests
from mednews.settings import settings

def fetch_clinical_trials(query: str = "AREA[StudyFirstPostDate]RANGE[2026-01-01,MAX]",
                          limit: int | None = None) -> list[dict]:
    limit = limit or settings.max_items_per_source
    params = {"query.term": query, "pageSize": min(limit, 100), "format": "json"}
    r = requests.get("https://clinicaltrials.gov/api/v2/studies", params=params, timeout=30)
    r.raise_for_status()
    out = []
    for x in r.json().get("studies", []):
        p = x.get("protocolSection", {})
        ident = p.get("identificationModule", {})
        status = p.get("statusModule", {})
        nct = ident.get("nctId")
        if not nct: continue
        out.append({
            "id": f"CTGOV:{nct}", "title": ident.get("briefTitle") or "Clinical trial",
            "source": "ClinicalTrials.gov",
            "source_url": f"https://clinicaltrials.gov/study/{nct}",
            "published_at": status.get("studyFirstPostDateStruct", {}).get("date"),
            "content_type": "Clinical trial record",
            "abstract": p.get("descriptionModule", {}).get("briefSummary"),
            "peer_review_status": "not_applicable",
            "attribution": "Source: ClinicalTrials.gov"
        })
    return out

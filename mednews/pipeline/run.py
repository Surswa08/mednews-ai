from mednews.adapters.pubmed import fetch_pubmed
from mednews.adapters.europe_pmc import fetch_europe_pmc
from mednews.adapters.openfda import fetch_openfda_recalls
from mednews.adapters.clinicaltrials import fetch_clinical_trials
from mednews.pipeline.summarize import summarize_record
from mednews.storage import save_feed, load_feed
from mednews.settings import settings

def deduplicate(items: list[dict]) -> list[dict]:
    seen, result = set(), []
    for item in items:
        key = (item.get("doi") or item.get("pmid") or item.get("id") or item.get("source_url") or "").lower()
        if key and key not in seen:
            seen.add(key); result.append(item)
    return result

def main():
    records = []
    for fetch in (fetch_pubmed, fetch_europe_pmc, fetch_openfda_recalls, fetch_clinical_trials):
        try:
            records.extend(fetch())
        except Exception as exc:
            # Keep pipeline resilient; production should emit structured logs/metrics.
            print(f"Source adapter failed ({fetch.__name__}): {exc}")
    records = deduplicate(records)
    previous = {x.get("id"): x for x in load_feed()}
    merged = []
    for item in records:
        old = previous.get(item.get("id"), {})
        item = {**old, **item}
        try:
            if (
                not item.get("summary")
                or "graph_entities" not in item
                or "graph_relationships" not in item
            ):
                item = summarize_record(item)
        except Exception as exc:
            print(f"Summarization failed for {item.get('id')}: {exc}")
            item["evidence_note"] = "AI summary unavailable; consult original source."
        merged.append(item)
    save_feed(merged)
    print(f"Saved {len(merged)} records")

if __name__ == "__main__":
    main()

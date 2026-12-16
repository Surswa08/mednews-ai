import json
from pathlib import Path
from mednews.settings import settings

def save_feed(records: list[dict]) -> None:
    payload = json.dumps(records, ensure_ascii=False, indent=2, default=str)
    if settings.gcs_bucket:
        from google.cloud import storage
        client = storage.Client(project=settings.gcp_project_id or None)
        bucket = client.bucket(settings.gcs_bucket)
        bucket.blob("feed.json").upload_from_string(payload, content_type="application/json")
    else:
        path = Path(settings.local_feed_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(payload, encoding="utf-8")

def load_feed() -> list[dict]:
    if settings.gcs_bucket:
        from google.cloud import storage
        client = storage.Client(project=settings.gcp_project_id or None)
        blob = client.bucket(settings.gcs_bucket).blob("feed.json")
        if not blob.exists(): return []
        return json.loads(blob.download_as_text())
    path = Path(settings.local_feed_path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []

from datetime import datetime, timezone
from pydantic import BaseModel, Field, HttpUrl

class Article(BaseModel):
    id: str
    title: str
    source: str
    source_url: HttpUrl
    published_at: str | None = None
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    category: str = "Medical Research"
    content_type: str = "Research"
    therapeutic_area: str | None = None
    peer_review_status: str = "unknown"
    abstract: str | None = None
    summary: str | None = None
    key_findings: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    evidence_note: str | None = None
    licence: str | None = None
    attribution: str | None = None
    doi: str | None = None
    pmid: str | None = None

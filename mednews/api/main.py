from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from mednews.graphrag import answer_question
from mednews.storage import load_feed

app = FastAPI(title="MedNews AI API", version="0.1.0",
              description="Informational medical research feed; not medical advice.")


class QuestionRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(request: QuestionRequest):
    return answer_question(request.question, load_feed())


@app.get("/articles")
def articles(q: str | None = None, source: str | None = None,
             category: str | None = None, limit: int = Query(50, ge=1, le=200)):
    data = load_feed()
    if q:
        ql = q.casefold()
        data = [x for x in data if ql in (x.get("title","") + " " + x.get("summary","") + " " + x.get("abstract","")).casefold()]
    if source: data = [x for x in data if x.get("source","").casefold() == source.casefold()]
    if category: data = [x for x in data if x.get("category","").casefold() == category.casefold()]
    return {"count": len(data[:limit]), "articles": data[:limit]}

@app.get("/articles/{article_id}")
def article(article_id: str):
    for item in load_feed():
        if item.get("id") == article_id: return item
    raise HTTPException(status_code=404, detail="Article not found")

import json

from mednews import graphrag


def test_retrieve_graph_context_expands_related_entities():
    articles = [
        {
            "id": "PMID:1",
            "title": "Metformin and cardiovascular outcomes",
            "source": "PubMed",
            "source_url": "https://example.test/1",
            "summary": "A study summary.",
            "graph_entities": [
                {"name": "metformin", "type": "drug"},
                {"name": "cardiovascular outcomes", "type": "outcome"},
            ],
            "graph_relationships": [
                {
                    "source": "metformin",
                    "relation": "was studied for",
                    "target": "cardiovascular outcomes",
                }
            ],
        },
        {
            "id": "PMID:2",
            "title": "A study of asthma",
            "summary": "An unrelated study.",
            "graph_entities": [{"name": "asthma", "type": "condition"}],
            "graph_relationships": [],
        },
    ]

    context = graphrag.retrieve_graph_context(
        "What does the graph say about metformin?", articles
    )

    assert [article["id"] for article in context["articles"]] == ["PMID:1"]
    assert context["relationships"] == [
        {
            "source": "metformin",
            "relation": "was studied for",
            "target": "cardiovascular outcomes",
            "article_id": "PMID:1",
        }
    ]


def test_answer_question_uses_provider_and_returns_supporting_sources(monkeypatch):
    class StubProvider:
        def generate(self, system_prompt: str, user_prompt: str) -> str:
            prompt = json.loads(user_prompt)
            assert prompt["question"] == "What was studied about metformin?"
            assert prompt["graph_context"]["articles"][0]["id"] == "PMID:1"
            return json.dumps({"answer": "The study assessed metformin. [PMID:1]"})

    monkeypatch.setattr(graphrag, "get_ai_provider", lambda: StubProvider())
    articles = [
        {
            "id": "PMID:1",
            "title": "Metformin study",
            "source": "PubMed",
            "source_url": "https://example.test/1",
            "abstract": "The abstract.",
            "graph_entities": [{"name": "metformin", "type": "drug"}],
            "graph_relationships": [],
        }
    ]

    result = graphrag.answer_question(
        "What was studied about metformin?", articles
    )

    assert result["answer"] == "The study assessed metformin. [PMID:1]"
    assert result["sources"][0]["source_url"] == "https://example.test/1"

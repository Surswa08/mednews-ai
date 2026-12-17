from mednews.adapters import pubmed


def test_fetch_pubmed_parses_xml_without_external_xml_parser(monkeypatch):
    class FakeResponse:
        def __init__(self, *, payload=None, content=b""):
            self.payload = payload
            self.content = content

        def raise_for_status(self):
            pass

        def json(self):
            return self.payload

    responses = iter(
        [
            FakeResponse(payload={"esearchresult": {"idlist": ["12345"]}}),
            FakeResponse(
                content=b"""<?xml version="1.0"?>
                <PubmedArticleSet>
                  <PubmedArticle>
                    <MedlineCitation>
                      <PMID>12345</PMID>
                      <Article>
                        <Journal>
                          <Title>Journal of Tests</Title>
                          <JournalIssue><PubDate><Year>2025</Year><Month>Jan</Month></PubDate></JournalIssue>
                        </Journal>
                        <ArticleTitle>Testing <i>XML</i> parsing</ArticleTitle>
                        <Abstract>
                          <AbstractText Label="BACKGROUND">First part.</AbstractText>
                          <AbstractText Label="RESULTS">Second part.</AbstractText>
                        </Abstract>
                      </Article>
                    </MedlineCitation>
                  </PubmedArticle>
                </PubmedArticleSet>"""
            ),
        ]
    )
    monkeypatch.setattr(pubmed.requests, "get", lambda *args, **kwargs: next(responses))

    records = pubmed.fetch_pubmed(limit=1)

    assert len(records) == 1
    assert records[0]["id"] == "PMID:12345"
    assert records[0]["title"] == "Testing XML parsing"
    assert records[0]["content_type"] == "Journal of Tests"
    assert records[0]["published_at"] == "2025 Jan"
    assert records[0]["abstract"] == "First part. Second part."

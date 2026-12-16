from mednews.pipeline.run import deduplicate

def test_deduplicate_by_id():
    rows = [{"id": "PMID:1", "title": "A"}, {"id": "PMID:1", "title": "A copy"}]
    assert len(deduplicate(rows)) == 1

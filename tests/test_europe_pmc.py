import pytest
import requests
from tenacity import wait_none

from mednews.adapters import europe_pmc


class FakeResponse:
    def __init__(self, status_code: int, payload: dict):
        self.status_code = status_code
        self.payload = payload

    def raise_for_status(self):
        if self.status_code >= 400:
            error = requests.HTTPError(f"HTTP {self.status_code}")
            error.response = self
            raise error

    def json(self):
        return self.payload


def test_fetch_europe_pmc_retries_transient_server_error(monkeypatch):
    monkeypatch.setattr(
        europe_pmc._get_search_results.retry, "wait", wait_none()
    )
    responses = iter(
        [
            FakeResponse(503, {}),
            FakeResponse(
                200,
                {
                    "resultList": {
                        "result": [
                            {
                                "id": "123",
                                "title": "Research article",
                                "pmid": "12345",
                            }
                        ]
                    }
                },
            ),
        ]
    )
    calls = []

    def fake_get(url, **kwargs):
        calls.append((url, kwargs))
        return next(responses)

    monkeypatch.setattr(europe_pmc.requests, "get", fake_get)

    records = europe_pmc.fetch_europe_pmc(limit=1)

    assert len(calls) == 2
    assert records[0]["id"] == "PMID:12345"


def test_fetch_europe_pmc_does_not_retry_permanent_client_error(monkeypatch):
    monkeypatch.setattr(
        europe_pmc._get_search_results.retry, "wait", wait_none()
    )
    calls = []

    def fake_get(url, **kwargs):
        calls.append(url)
        return FakeResponse(400, {})

    monkeypatch.setattr(europe_pmc.requests, "get", fake_get)

    with pytest.raises(requests.HTTPError):
        europe_pmc.fetch_europe_pmc(limit=1)

    assert len(calls) == 1

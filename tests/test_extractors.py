import time
from datetime import date
from decimal import Decimal

import httpx
import pytest

from src.extract.fx import DEFAULT_QUOTES, fetch_fx_rates
from src.extract.treasury import fetch_debt_to_penny, fetch_interest_rates

MOCK_DEBT_PAGE_1 = {
    "data": [
        {
            "record_date": "2024-10-01",
            "tot_pub_debt_out_amt": "35464673929171.69",
            "debt_held_public_amt": "28307295932613.21",
            "intragov_hold_amt": "7157377996558.48",
        }
    ],
    "meta": {"total-count": 2, "total-pages": 2},
}

MOCK_DEBT_PAGE_2 = {
    "data": [
        {
            "record_date": "2024-10-02",
            "tot_pub_debt_out_amt": "35500000000000.00",
            "debt_held_public_amt": "28340000000000.00",
            "intragov_hold_amt": "7160000000000.00",
        }
    ],
    "meta": {"total-count": 2, "total-pages": 2},
}

MOCK_TREASURY_EMPTY = {
    "data": [],
    "meta": {"total-count": 0, "total-pages": 0},
}

MOCK_INTEREST_RESPONSE = {
    "data": [
        {
            "record_date": "2024-09-30",
            "security_type_desc": "Marketable",
            "security_desc": "Treasury Bills",
            "avg_interest_rate_amt": "5.214",
        }
    ],
    "meta": {"total-count": 1, "total-pages": 1},
}

MOCK_FX_RATES = [
    {"date": "2024-10-01", "base": "USD", "quote": "THB", "rate": 32.45},
    {"date": "2024-10-01", "base": "USD", "quote": "JPY", "rate": 143.82},
]


def test_fetch_debt_to_penny_merges_multiple_pages(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(time, "sleep", lambda _: None)

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["page[size]"] == "1000"
        assert request.url.params["sort"] == "record_date"
        assert (
            request.url.params["filter"]
            == "record_date:gte:2024-10-01,record_date:lte:2024-10-02"
        )
        page = request.url.params["page[number]"]
        payload = MOCK_DEBT_PAGE_1 if page == "1" else MOCK_DEBT_PAGE_2
        return httpx.Response(200, json=payload)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        records = fetch_debt_to_penny(
            date(2024, 10, 1), date(2024, 10, 2), client=client
        )

    assert len(records) == 2
    assert records[0].record_date == date(2024, 10, 1)
    assert records[0].tot_pub_debt_out_amt == Decimal("35464673929171.69")
    assert records[0].debt_held_public_amt == Decimal("28307295932613.21")
    assert records[0].intragov_hold_amt == Decimal("7157377996558.48")

    assert records[1].record_date == date(2024, 10, 2)
    assert records[1].tot_pub_debt_out_amt == Decimal("35500000000000.00")
    assert records[1].debt_held_public_amt == Decimal("28340000000000.00")
    assert records[1].intragov_hold_amt == Decimal("7160000000000.00")


def test_fetch_debt_to_penny_returns_empty_list_when_no_pages(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(time, "sleep", lambda _: None)
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(200, json=MOCK_TREASURY_EMPTY)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        records = fetch_debt_to_penny(
            date(2024, 10, 1), date(2024, 10, 2), client=client
        )

    assert records == []
    assert calls == 1


def test_fetch_interest_rates_parses_single_date_response() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/avg_interest_rates")
        assert request.url.params["filter"] == "record_date:gte:2024-09-30"
        return httpx.Response(200, json=MOCK_INTEREST_RESPONSE)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        records = fetch_interest_rates(date(2024, 9, 30), client=client)

    assert len(records) == 1
    assert records[0].record_date == date(2024, 9, 30)
    assert records[0].security_type_desc == "Marketable"
    assert records[0].security_desc == "Treasury Bills"
    assert records[0].avg_interest_rate_amt == Decimal("5.214")


def test_fetch_fx_rates_sends_gzip_header_and_parses_rates() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["accept-encoding"] == "gzip, deflate"
        assert request.url.params["base"] == "USD"
        assert request.url.params["quotes"] == DEFAULT_QUOTES
        assert request.url.params["from"] == "2024-10-01"
        assert request.url.params["to"] == "2024-10-02"
        return httpx.Response(200, json=MOCK_FX_RATES)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        records = fetch_fx_rates(
            date(2024, 10, 1), date(2024, 10, 2), client=client
        )

    assert len(records) == 2
    assert records[0].record_date == date(2024, 10, 1)
    assert records[0].base == "USD"
    assert records[0].quote == "THB"
    assert records[0].rate == Decimal("32.45")
    assert records[1].quote == "JPY"
    assert records[1].rate == Decimal("143.82")


def test_get_with_retry_retries_on_503_then_succeeds(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(time, "sleep", lambda _: None)
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(503)
        return httpx.Response(200, json=MOCK_TREASURY_EMPTY)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        records = fetch_debt_to_penny(date(2024, 10, 1), client=client)

    assert records == []
    assert calls == 2


def test_get_with_retry_retries_on_transport_error_then_succeeds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(time, "sleep", lambda _: None)
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise httpx.ConnectError("connection dropped", request=request)
        return httpx.Response(200, json=MOCK_FX_RATES)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        records = fetch_fx_rates(date(2024, 10, 1), client=client)

    assert len(records) == 2
    assert calls == 2


def test_get_with_retry_fails_immediately_on_404(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(time, "sleep", lambda _: None)
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(404)

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(httpx.HTTPStatusError),
    ):
        fetch_debt_to_penny(date(2024, 10, 1), client=client)

    assert calls == 1


@pytest.mark.parametrize(
    "fetcher",
    [fetch_debt_to_penny, fetch_interest_rates, fetch_fx_rates],
)
def test_fetchers_raise_value_error_when_end_date_before_start_date(
    fetcher: object,
) -> None:
    with pytest.raises(ValueError, match="end_date must be >= start_date"):
        fetcher(date(2024, 10, 2), date(2024, 10, 1))

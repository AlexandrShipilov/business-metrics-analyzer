from decimal import Decimal

import httpx
import pytest
import respx

from src.domain.exceptions import ExternalServiceError
from src.infrastructure.external.rate_client import RateClient


RATE_URL = "https://api.frankfurter.dev/v1/latest?base=USD&symbols=EUR"


@pytest.fixture(autouse=True)
def ignore_proxies_for_mocked_requests(monkeypatch):
    monkeypatch.setenv("NO_PROXY", "*")


@respx.mock
def test_get_rate_success():
    route = respx.get(RATE_URL).mock(
        return_value=httpx.Response(200, json={"rates": {"EUR": 0.92}})
    )

    assert RateClient().get_rate("USD", "EUR") == Decimal("0.92")
    assert route.call_count == 1


@respx.mock
def test_get_rate_retry_then_fail():
    route = respx.get(RATE_URL).mock(side_effect=httpx.ConnectError("network"))

    with pytest.raises(ExternalServiceError):
        RateClient().get_rate("USD", "EUR")

    assert route.call_count == 3
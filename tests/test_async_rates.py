import asyncio
import time
from decimal import Decimal

import httpx
import pytest
import respx

from src.infrastructure.external.async_rate_client import (
    fetch_rate,
    fetch_rates_concurrently,
)

FRANKFURTER_URL = "https://api.frankfurter.dev/v1/latest"

PAIRS = [
    ("USD", "RUB"),
    ("USD", "EUR"),
    ("EUR", "RUB"),
    ("GBP", "RUB"),
    ("USD", "GBP"),
]


@pytest.fixture(autouse=True)
def ignore_proxies_for_mocked_requests(monkeypatch):
    monkeypatch.setenv("NO_PROXY", "*")


@pytest.mark.asyncio
@respx.mock
async def test_fetch_rates_concurrently():
    respx.get(FRANKFURTER_URL).mock(
        return_value=httpx.Response(200, json={"rates": {"RUB": 92.5, "EUR": 0.92}})
    )

    result = await fetch_rates_concurrently([("USD", "RUB"), ("USD", "EUR")])

    assert result["USD/RUB"] == Decimal("92.5")
    assert result["USD/EUR"] == Decimal("0.92")


@pytest.mark.asyncio
@respx.mock
async def test_fetch_rates_concurrently_single_failure_returns_zero():
    respx.get(FRANKFURTER_URL, params={"base": "USD", "symbols": "RUB"}).mock(
        side_effect=httpx.ConnectError("network down")
    )
    respx.get(FRANKFURTER_URL, params={"base": "USD", "symbols": "EUR"}).mock(
        return_value=httpx.Response(200, json={"rates": {"EUR": 0.92}})
    )

    result = await fetch_rates_concurrently([("USD", "RUB"), ("USD", "EUR")])

    assert result["USD/RUB"] == Decimal("0.00")
    assert result["USD/EUR"] == Decimal("0.92")


async def fetch_rates_sequentially(pairs: list[tuple[str, str]]) -> dict[str, Decimal]:
    """Отправляет запросы по одному и ждёт завершения каждого."""
    async with httpx.AsyncClient(timeout=5.0) as client:
        output = {}
        for base, target in pairs:
            try:
                output[f"{base}/{target}"] = await fetch_rate(client, base, target)
            except Exception:
                output[f"{base}/{target}"] = Decimal("0.00")
        return output


@pytest.mark.asyncio
@respx.mock
async def test_concurrent_faster_than_sequential(capsys):
    async def slow_response(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(0.5)
        target = request.url.params["symbols"]
        return httpx.Response(200, json={"rates": {target: 1.0}})

    respx.get(FRANKFURTER_URL).mock(side_effect=slow_response)

    start = time.perf_counter()
    sequential = await fetch_rates_sequentially(PAIRS)
    sequential_seconds = time.perf_counter() - start

    start = time.perf_counter()
    concurrent = await fetch_rates_concurrently(PAIRS)
    concurrent_seconds = time.perf_counter() - start

    with capsys.disabled():
        print(
            f"\n5 запросов: последовательно {sequential_seconds:.2f} с, "
            f"конкурентно {concurrent_seconds:.2f} с"
        )

    assert sequential == concurrent
    assert concurrent_seconds < sequential_seconds
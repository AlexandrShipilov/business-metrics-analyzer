"""Асинхронный клиент курсов валют с конкурентными запросами.

В отличие от синхронного ``RateClient``, который выполняет запросы по одному,
здесь все пары валют запрашиваются одновременно через ``asyncio.gather``
на одном ``httpx.AsyncClient``.
"""

import asyncio
from decimal import Decimal

import httpx

FRANKFURTER_URL = "https://api.frankfurter.dev/v1/latest"


async def fetch_rate(client: httpx.AsyncClient, base: str, target: str) -> Decimal:
    response = await client.get(
        FRANKFURTER_URL,
        params={"base": base, "symbols": target},
    )
    response.raise_for_status()
    return Decimal(str(response.json()["rates"][target]))


async def fetch_rates_concurrently(pairs: list[tuple[str, str]]) -> dict[str, Decimal]:
    async with httpx.AsyncClient(timeout=5.0) as client:
        # return_exceptions=True предпочтительнее «падения» всей пачки:
        # без него первое же исключение пробрасывается из gather, и вызывающий
        # код теряет результаты всех остальных запросов, а задачи, ещё
        # выполняющиеся в фоне, завершаются с непрочитанными исключениями.
        # С return_exceptions=True ошибка превращается в обычный элемент
        # итогового списка: каждая пара получает свой результат, и единичный
        # сбой (например, тайм-аут одного курса) не лишает нас остальных.
        # Для импорта данных частичный успех лучше полного отказа:
        # 9 курсов из 10 полезнее, чем 0 из 10.
        results = await asyncio.gather(
            *(fetch_rate(client, base, target) for base, target in pairs),
            return_exceptions=True,
        )
    output = {}
    for (base, target), result in zip(pairs, results):
        if isinstance(result, Exception):
            output[f"{base}/{target}"] = Decimal("0.00")
        else:
            output[f"{base}/{target}"] = result
    return output

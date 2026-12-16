from decimal import Decimal, InvalidOperation

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from src.domain.exceptions import ExternalServiceError


class RateClient:
    BASE_URL = "https://api.frankfurter.dev/v1"

    def __init__(self, timeout: float = 5.0):
        self.timeout = timeout

    def get_rate(self, from_currency: str, to_currency: str) -> Decimal:
        try:
            response = self._request_rate(from_currency, to_currency)
            return Decimal(str(response.json()["rates"][to_currency]))
        except (httpx.HTTPError, KeyError, TypeError, ValueError, InvalidOperation) as exc:
            raise ExternalServiceError(f"Ошибка получения курса: {exc}") from exc

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, max=4),
        retry=retry_if_exception_type(httpx.TransportError),
        reraise=True,
    )
    def _request_rate(self, from_currency: str, to_currency: str) -> httpx.Response:
        response = httpx.get(
            f"{self.BASE_URL}/latest",
            params={"base": from_currency, "symbols": to_currency},
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response
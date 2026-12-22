"""API koruma katmanı: istek kimliği ve log, isteğe bağlı API anahtarı, istek sınırı.

- **İstek kimliği:** Her yanıta ``X-Request-ID`` eklenir (istemci gönderdiyse aynısı).
  Her istek ``adapt.api`` logger'ına yöntem, yol, durum ve süreyle yazılır.
- **API anahtarı (isteğe bağlı):** ``ADAPT_API_KEY`` ayarlıysa ``/api`` altındaki yazma
  istekleri (POST/PUT/PATCH/DELETE) ``X-API-Key`` başlığı ister. Ayarlı değilse (yerel
  demo) davranış değişmez. Okuma istekleri açık kalır: arayüz yalnız bu bilgisayardan
  erişilir (``api_host=127.0.0.1``).
- **İstek sınırı:** Aynı istemciden dakikada en fazla ``ADAPT_RATE_LIMIT_PER_MINUTE``
  yazma isteği (varsayılan 240; 0 = kapalı). Aşılırsa 429 ve ``Retry-After``.
"""

from __future__ import annotations

import hmac
import logging
import time
import uuid
from collections import defaultdict, deque

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from adapt_vision.domain.errors import AppError, ErrorCode

WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
WINDOW_SECONDS = 60.0
log = logging.getLogger("adapt.api")


class RateLimiter:
    """İstemci başına kayan pencere sayacı (tek süreç içinde; çok süreçte ters vekil sunucu
    veya ortak bir depo gerekir, docs/scaling_plan.md)."""

    def __init__(self, per_minute: int, clock=time.monotonic):
        self.per_minute = per_minute
        self.clock = clock
        self.hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, client: str) -> float | None:
        """İzin varsa None, yoksa kaç saniye sonra tekrar denenebileceği."""
        if self.per_minute <= 0:
            return None
        now = self.clock()
        window = self.hits[client]
        while window and now - window[0] >= WINDOW_SECONDS:
            window.popleft()
        if len(window) >= self.per_minute:
            return max(0.0, WINDOW_SECONDS - (now - window[0]))
        window.append(now)
        return None


def install(app: FastAPI, api_key: str | None, rate_limit_per_minute: int) -> None:
    limiter = RateLimiter(rate_limit_per_minute)
    app.state.rate_limiter = limiter

    @app.middleware("http")
    async def _guard(request: Request, call_next):
        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:16]
        started = time.perf_counter()
        response = None
        writing = request.method in WRITE_METHODS and request.url.path.startswith("/api/")
        if writing and api_key:
            given = request.headers.get("x-api-key", "")
            if not hmac.compare_digest(given.encode(), api_key.encode()):
                error = AppError(ErrorCode.UNAUTHORIZED,
                                 "Bu işlem için geçerli bir API anahtarı (X-API-Key) gerekli.",
                                 401)
                response = JSONResponse(error.to_dict(), status_code=401)
        if response is None and writing:
            client = request.client.host if request.client else "unknown"
            retry = limiter.check(client)
            if retry is not None:
                error = AppError(ErrorCode.RATE_LIMITED,
                                 "Çok fazla istek: biraz bekleyip yeniden deneyin.", 429)
                response = JSONResponse(error.to_dict(), status_code=429,
                                        headers={"Retry-After": str(int(retry) + 1)})
        if response is None:
            response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        if request.url.path.startswith("/api/"):
            log.info("%s %s → %s", request.method, request.url.path, response.status_code,
                     extra={"request_id": request_id, "method": request.method,
                            "path": request.url.path, "status": response.status_code,
                            "duration_ms": round((time.perf_counter() - started) * 1000, 1)})
        return response

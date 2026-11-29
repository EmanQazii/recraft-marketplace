"""Request hardening (task 7.3): auth rate limits and a request body size cap.

Rate limits are a sliding window kept in process memory. The production plan runs a single API
process, so this is enough; with several workers each one would count on its own, and the
limiter would move to Redis or Postgres.
"""

import json
import math
import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import get_settings
from app.core.errors import ERROR_CODES, AppError, _body


class SlidingWindow:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def hit(self, key: str, limit: int, window: int) -> int | None:
        """Record one attempt. Returns None if allowed, otherwise seconds until the next slot."""
        now = time.monotonic()
        with self._lock:
            q = self._hits[key]
            while q and q[0] <= now - window:
                q.popleft()
            if len(q) >= limit:
                return max(1, math.ceil(q[0] + window - now))
            q.append(now)
            return None

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


limiter = SlidingWindow()


def client_ip(request: Request) -> str:
    # Behind Caddy, uvicorn runs with --proxy-headers so request.client is the real address.
    return request.client.host if request.client else "unknown"


def check_rate(bucket: str, *keys: str) -> None:
    """Raise 429 RATE_LIMITED if any key for this bucket ("login", "register", "refresh") is over."""
    s = get_settings()
    if not s.rate_limit_enabled:
        return
    limit, window = getattr(s, f"{bucket}_limit"), getattr(s, f"{bucket}_window_seconds")
    waits = [w for k in keys if (w := limiter.hit(f"{bucket}:{k}", limit, window)) is not None]
    if waits:
        wait = max(waits)
        raise AppError("RATE_LIMITED", details={"retry_after_seconds": wait}, headers={"Retry-After": str(wait)})


class BodySizeLimit:
    """Refuse bodies over the cap with 413 REQUEST_TOO_LARGE.

    Content-Length is checked before the route runs. A chunked body without one is counted as it
    streams in: past the cap the stream is cut short, and whatever the route answers to the cut
    body is replaced by the 413.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        s = get_settings()
        headers = dict(scope.get("headers") or [])
        multipart = headers.get(b"content-type", b"").startswith(b"multipart/")
        cap = s.max_body_kb * 1024 + (s.image_max_upload_mb * 1024 * 1024 if multipart else 0)

        length = headers.get(b"content-length")
        if length is not None and length.isdigit() and int(length) > cap:
            await self._reject(send, cap)
            return

        seen, over, started = 0, False, False

        async def counted() -> Message:
            nonlocal seen, over
            if over:
                return {"type": "http.disconnect"}
            msg = await receive()
            if msg["type"] == "http.request":
                seen += len(msg.get("body", b""))
                if seen > cap:
                    over = True
                    return {"type": "http.request", "body": b"", "more_body": False}
            return msg

        async def guarded(msg: Message) -> None:
            nonlocal started
            if over:
                if msg["type"] == "http.response.start" and not started:
                    started = True
                    await self._reject(send, cap)
                return
            if msg["type"] == "http.response.start":
                started = True
            await send(msg)

        await self.app(scope, counted, guarded)

    @staticmethod
    async def _reject(send: Send, cap: int) -> None:
        c = ERROR_CODES["REQUEST_TOO_LARGE"]
        body = json.dumps(_body(c.code, c.message, {"max_bytes": cap})).encode()
        await send({"type": "http.response.start", "status": c.status,
                    "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode()),
                                (b"connection", b"close")]})
        await send({"type": "http.response.body", "body": body})

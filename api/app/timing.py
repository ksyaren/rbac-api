"""Server-side processing time (implementation notes, section 1).

A pure ASGI middleware (cheaper than BaseHTTPMiddleware) that measures the time from the
moment the request reaches the application until the response headers are sent, with
time.perf_counter(). The value is returned in two headers:

    X-Process-Time-Ms: 3.120
    Server-Timing: app;dur=3.120

It wraps routing, the JWT check, the RBAC check, the document service and the database
calls, so the difference between versions is measured without network noise.
"""
import time


class ProcessTimeMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        start = time.perf_counter()

        async def send_with_timing(message):
            if message["type"] == "http.response.start":
                elapsed_ms = (time.perf_counter() - start) * 1000.0
                value = f"{elapsed_ms:.3f}".encode()
                headers = list(message.get("headers", []))
                headers.append((b"x-process-time-ms", value))
                headers.append((b"server-timing", b"app;dur=" + value))
                message["headers"] = headers
            await send(message)

        await self.app(scope, receive, send_with_timing)

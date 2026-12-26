"""FR6: every denied request (HTTP 401/403) is written to the audit log
with time, user, endpoint and reason (JSON lines)."""
import json
import logging
import os
from datetime import datetime, timezone
from typing import Optional

from fastapi import Request

from .config import settings

_logger = logging.getLogger("audit")
_logger.setLevel(logging.INFO)
_logger.propagate = False

os.makedirs(os.path.dirname(settings.audit_log_path) or ".", exist_ok=True)
_handler = logging.FileHandler(settings.audit_log_path, encoding="utf-8")
_handler.setFormatter(logging.Formatter("%(message)s"))
_logger.addHandler(_handler)


def _client_ip(request: Request) -> Optional[str]:
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else None


def log_denied(
    request: Request,
    status: int,
    reason: str,
    user_id: Optional[int] = None,
    username: Optional[str] = None,
) -> None:
    record = {
        "time": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "status": status,
        "user_id": user_id,
        "username": username,
        "method": request.method,
        "endpoint": request.url.path,
        "reason": reason,
        "client_ip": _client_ip(request),
        "version": settings.rbac_version,
    }
    _logger.info(json.dumps(record, ensure_ascii=False))

"""
HTTP 信封响应工具。

作用：把 ok/fail/ArwError 变成 JSONResponse；http_hint 来自 yaml。
"""

from __future__ import annotations

from typing import Any

from fastapi.responses import JSONResponse

from app.platform.envelope import Envelope, fail, ok
from app.platform.errors import ArwError
from app.platform.status_codes import list_codes


def _http_for(code: str) -> int:
    for c in list_codes():
        if c["code"] == code:
            return int(c.get("http_hint") or 200)
    return 500


def json_ok(data: Any, message: str = "ok", request_id: str | None = None) -> JSONResponse:
    body = ok(data, message=message, request_id=request_id)
    return JSONResponse(body, status_code=200)


def json_code(
    code: str,
    message: str,
    data: Any = None,
    request_id: str | None = None,
) -> JSONResponse:
    body = fail(code, message, data=data, request_id=request_id)
    return JSONResponse(body, status_code=_http_for(code))


def json_accepted(data: Any, message: str = "accepted") -> JSONResponse:
    body = Envelope(
        code="ARW_ACCEPTED",
        message=message,
        data=data,
        request_id=__import__("uuid").uuid4().hex,
    ).model_dump()
    return JSONResponse(body, status_code=202)


def from_arw(exc: ArwError) -> JSONResponse:
    return json_code(exc.code, exc.message, data=exc.data)

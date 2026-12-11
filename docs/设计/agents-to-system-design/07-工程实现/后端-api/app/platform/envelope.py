"""
平台响应信封。

作用：统一 API 输出形态，与状态码真源对齐。
业务关联：产品规格信封 { code, message, data, request_id, trace? }。
上游：各 Controller。
下游：前端 client。
关联文档：03-机读契约/状态码.yaml · API-MUST.md
"""

from __future__ import annotations

import uuid
from typing import Any

from pydantic import BaseModel, Field


class Envelope(BaseModel):
    """标准响应信封。"""

    # 业务状态码，如 ARW_OK
    code: str = Field(description="业务状态码，与 status_codes.yaml 同源")
    # 可读说明（可后续 i18n）
    message: str = Field(description="对人可读的说明")
    # 业务载荷；失败时多为 null 或诊断对象
    data: Any = Field(description="业务数据载荷")
    # 单次请求关联 ID
    request_id: str = Field(description="请求关联 ID")
    # 可选追踪
    trace: str | None = Field(default=None, description="可选链路追踪")


def ok(data: Any, message: str = "ok", request_id: str | None = None) -> dict[str, Any]:
    """
    构造成功信封。

    功能：返回 code=ARW_OK 的 dict（可直接 JSONResponse）。
    上游：health / meta 等只读接口。
    """
    return Envelope(
        code="ARW_OK",
        message=message,
        data=data,
        request_id=request_id or str(uuid.uuid4()),
    ).model_dump()


def fail(
    code: str,
    message: str,
    data: Any = None,
    request_id: str | None = None,
) -> dict[str, Any]:
    """
    构造失败信封。

    功能：返回指定 ARW_* 码；禁止自造非 yaml 中的 code。
    """
    return Envelope(
        code=code,
        message=message,
        data=data,
        request_id=request_id or str(uuid.uuid4()),
    ).model_dump()

"""
状态码加载器。

作用：从机读契约 yaml 加载 ARW_*，禁止手写第二套。
业务关联：SMART M4 · 前后端同源。
上游：启动、/api/v1/meta/status-codes。
下游：envelope / 校验。
关联文档：03-机读契约/状态码.yaml
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

# 资料根：.../agents-to-system-design
_CONTRACT = (
    Path(__file__).resolve().parents[4] / "03-机读契约" / "状态码.yaml"
)


@lru_cache(maxsize=1)
def load_status_doc() -> dict[str, Any]:
    """
    加载状态码真源文档。

    返回：yaml 根对象（含 codes 列表）。
    """
    if not _CONTRACT.is_file():
        raise FileNotFoundError(f"状态码真源缺失: {_CONTRACT}")
    with _CONTRACT.open(encoding="utf-8") as f:
        doc = yaml.safe_load(f)
    if not isinstance(doc, dict) or "codes" not in doc:
        raise ValueError("状态码.yaml 格式非法：缺 codes")
    return doc


def list_codes() -> list[dict[str, Any]]:
    """返回 codes[] 列表（供 meta API）。"""
    return list(load_status_doc()["codes"])


def known_code_set() -> set[str]:
    """所有合法 code 集合。"""
    return {c["code"] for c in list_codes()}

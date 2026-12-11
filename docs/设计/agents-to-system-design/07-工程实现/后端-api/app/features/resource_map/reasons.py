# -*- coding: utf-8 -*-
"""
resource_map · reason 常量（策略 L8 全集）。

作用：统一 report/autofill/promote 的 reason 字面量，禁止散落魔法串。
业务关联：资料预处理总线软失败可观测。
上游：ensure / autofill / promote / pack。
下游：artifacts["resource_map"]、report.json。
关联文档：策略附录 L8；FD §7.2。
"""
from __future__ import annotations

# 策略 L8 全集（不可缺）
RESOURCE_MAP_DISABLED = "resource_map_disabled"
NO_OBJECT_KEY = "no_object_key"
NO_SOURCE_REF = "no_source_ref"
OPENAPI_MISS = "openapi_miss"
SQL_MISS = "sql_miss"
UNRESOLVED = "unresolved"
REJECTED = "rejected"
CONTRADICTION = "contradiction"
OPENAPI_FETCH_FAILED = "openapi_fetch_failed"
AUTH_FAILED = "auth_failed"
NO_META_DOC_FETCH_TEMPLATE = "no_meta_doc_fetch_template"
SQL_EXPORT_FAILED = "sql_export_failed"
PACK_OK = "pack_ok"
AUTOFILL_SKIPPED = "autofill_skipped"
LLM_UNVERIFIED = "llm_unverified"

# 实现向扩展（可导入，不替代 L8）
MANIFEST_PRESENT = "manifest_present"
FINGERPRINT_UNCHANGED = "fingerprint_unchanged"
FIELDS_TRUNCATED = "fields_truncated"
RESOURCE_MAP_ERROR = "resource_map_error"
OPENAPI_ALREADY_HIT = "openapi_already_hit"

L8_ALL: tuple[str, ...] = (
    RESOURCE_MAP_DISABLED,
    NO_OBJECT_KEY,
    NO_SOURCE_REF,
    OPENAPI_MISS,
    SQL_MISS,
    UNRESOLVED,
    REJECTED,
    CONTRADICTION,
    OPENAPI_FETCH_FAILED,
    AUTH_FAILED,
    NO_META_DOC_FETCH_TEMPLATE,
    SQL_EXPORT_FAILED,
    PACK_OK,
    AUTOFILL_SKIPPED,
    LLM_UNVERIFIED,
)

__all__ = [
    "L8_ALL",
    "AUTH_FAILED",
    "AUTOFILL_SKIPPED",
    "CONTRADICTION",
    "FIELDS_TRUNCATED",
    "FINGERPRINT_UNCHANGED",
    "LLM_UNVERIFIED",
    "MANIFEST_PRESENT",
    "NO_META_DOC_FETCH_TEMPLATE",
    "NO_OBJECT_KEY",
    "NO_SOURCE_REF",
    "OPENAPI_ALREADY_HIT",
    "OPENAPI_FETCH_FAILED",
    "OPENAPI_MISS",
    "PACK_OK",
    "REJECTED",
    "RESOURCE_MAP_DISABLED",
    "RESOURCE_MAP_ERROR",
    "SQL_EXPORT_FAILED",
    "SQL_MISS",
    "UNRESOLVED",
]

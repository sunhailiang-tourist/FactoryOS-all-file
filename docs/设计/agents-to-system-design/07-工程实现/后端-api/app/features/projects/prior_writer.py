# -*- coding: utf-8 -*-
"""
先验资料台 · 进程内单写者。

作用：串行化 library_index / approvals / fetch_log / 文件落盘，防并发半文件。
业务关联：蓝图 §5.2 · §7.1。
上游：prior_library。
下游：文件系统。
门禁：不碰 tables/ 内容；不碰 reverse_jobs。
"""
from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.features.projects.prior_paths import (
    APPROVALS_REL,
    FETCH_LOG_REL,
    INDEX_SCHEMA,
    index_path,
)
from app.platform.errors import ArwError

_LOCK = threading.RLock()


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class PriorWriter:
    """
    功能：先验库独占写入口。
    业务含义：所有 index/审批/拉取日志/文件字节经此锁；读可无锁但写后可见性由调用方负责。
    """

    def __init__(self, prior_root: Path) -> None:
        self.prior_root = prior_root

    def locked(self):
        """上下文：持进程锁。"""
        return _LOCK

    def read_index(self) -> dict[str, Any]:
        """
        功能：读 library_index.json。
        """
        path = index_path(self.prior_root)
        if not path.is_file():
            raise ArwError("ARW_INTERNAL_ERROR", "library_index 不存在，须先 ensure")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ArwError("ARW_INTERNAL_ERROR", f"library_index 损坏: {exc}") from exc
        if not isinstance(data, dict):
            raise ArwError("ARW_INTERNAL_ERROR", "library_index 根须为 object")
        return data

    def write_index(self, index: dict[str, Any]) -> None:
        """
        功能：原子写回 index（同目录临时文件 + replace）。
        """
        path = index_path(self.prior_root)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = dict(index)
        payload["schema"] = payload.get("schema") or INDEX_SCHEMA
        payload["updated_at"] = _utc_now_iso()
        tmp = path.with_suffix(".json.tmp")
        text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(path)

    def append_jsonl(self, rel: str, record: dict[str, Any]) -> None:
        """
        功能：追加一行 JSONL（approvals / fetch_log）。
        """
        path = self.prior_root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        row = dict(record)
        row.setdefault("at", _utc_now_iso())
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    def append_approval(self, record: dict[str, Any]) -> None:
        self.append_jsonl(APPROVALS_REL, record)

    def append_fetch_log(self, record: dict[str, Any]) -> None:
        self.append_jsonl(FETCH_LOG_REL, record)

    def write_bytes_atomic(self, dest: Path, data: bytes) -> None:
        """
        功能：原子写文件字节；失败不留半文件（tmp 清理）。
        """
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".tmp")
        try:
            tmp.write_bytes(data)
            tmp.replace(dest)
        except Exception:
            if tmp.is_file():
                try:
                    tmp.unlink()
                except OSError:
                    pass
            raise

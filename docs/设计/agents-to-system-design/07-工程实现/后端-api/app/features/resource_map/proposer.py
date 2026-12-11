# -*- coding: utf-8 -*-
"""
resource_map · Agent Proposer（粗加工）。

作用：确定性扫描资料仓 + 叶身份 → proposals（强制 source_ref）；不定案、不写 pack。
业务关联：两段式 A 段；默认无 LLM；禁 T_{id} 默认公式（G14）。
上游：ensure_leaf_resource_map。
下游：promote。
关联文档：FD §2。
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Literal

from app.features.resource_map import openapi_index, meta_tables


def _pid(channel: str, kind: str, canonical: str) -> str:
    return hashlib.sha1(f"{channel}|{kind}|{canonical}".encode("utf-8")).hexdigest()[:16]


def _emit(
    *,
    channel: str,
    kind: str,
    value: dict[str, Any],
    source_ref: dict[str, Any],
    drafted_by: str = "rules",
    reason: str = "",
) -> dict[str, Any]:
    """功能：构造一条 proposed 提案（缺 source_ref 不得调用）。"""
    canon = str(value.get("key") or value.get("op_id") or value.get("table_name") or value)
    row: dict[str, Any] = {
        "id": _pid(channel, kind, canon),
        "channel": channel,
        "kind": kind,
        "value": value,
        "source_ref": source_ref,
        "drafted_by": drafted_by,
        "status": "proposed",
    }
    if reason:
        row["reason"] = reason
    return row


def run_proposer(
    *,
    project_id: str,
    project_root: Path,
    leaf_dir: Path,
    object_keys: dict[str, str],
    drafted_by_default: Literal["rules"] = "rules",
    enable_llm: bool = False,
) -> list[dict]:
    """
    功能：跑确定性通道产出 proposals；内部吞异常，尽量返回已收集项。
    业务含义：不定案；无 source_ref 的条目不进入返回列表。
    """
    _ = (project_id, drafted_by_default)
    proposals: list[dict[str, Any]] = []
    try:
        # C1 leaf_registry
        for key_type, key in (object_keys or {}).items():
            key_s = str(key or "").strip()
            if not key_s:
                continue
            rel = "注册文档.md"
            if leaf_dir and (Path(leaf_dir) / "注册文档.md").is_file():
                rel = "注册文档.md"
            proposals.append(
                _emit(
                    channel="leaf_registry",
                    kind="object_key",
                    value={"key_type": str(key_type), "key": key_s},
                    source_ref={
                        "channel": "leaf_registry",
                        "rel_path": rel,
                        "locator": str(key_type),
                        "via": "proposer",
                    },
                )
            )

        # C2 openapi
        apis = openapi_index.load_apis(project_root)
        vals = {str(v) for v in (object_keys or {}).values() if str(v).strip()}
        seen_ops: set[str] = set()
        for api in apis:
            if api.get("kind") != "form_operation":
                continue
            fid = str(api.get("form_id") or "").strip()
            if not fid:
                continue
            if vals and fid not in vals:
                continue
            api_id = str(api.get("id") or "")
            op_id = api_id.split(".")[-1] if api_id else str(api.get("name") or "")
            if not op_id:
                continue
            dedupe = f"{fid}:{op_id}"
            if dedupe in seen_ops:
                continue
            seen_ops.add(dedupe)
            title = str(api.get("summary") or api.get("name") or op_id)
            value: dict[str, Any] = {"op_id": op_id, "title": title, "text": title}
            if api.get("path"):
                value["meta_path"] = api.get("path")
            proposals.append(
                _emit(
                    channel="openapi",
                    kind="op_hint",
                    value=value,
                    source_ref={
                        "channel": "openapi",
                        "rel_path": str(api.get("_rel_path") or "先验资料数据/library/OpenAPI"),
                        "locator": api_id or op_id,
                        "via": "proposer",
                    },
                )
            )

        # C4 meta TableName（作用域）；C3 不拼 T_{id}
        meta_keys = list(vals) if vals else []
        if not meta_keys:
            metas = [a for a in apis if a.get("kind") == "business_meta"]
            if len(metas) == 1:
                meta_keys = [str(metas[0].get("id") or metas[0].get("form_id") or "")]
        seen_tables: set[str] = set()
        for key in meta_keys:
            if not key:
                continue
            for meta in openapi_index.iter_business_meta(apis, key):
                for tn in meta_tables.extract_scoped_table_names(meta):
                    if tn in seen_tables:
                        continue
                    seen_tables.add(tn)
                    proposals.append(
                        _emit(
                            channel="meta",
                            kind="table",
                            value={"table_name": tn},
                            source_ref={
                                "channel": "meta",
                                "rel_path": str(meta.get("_rel_path") or "先验资料数据/library/OpenAPI"),
                                "locator": f"TableName={tn}",
                                "via": "meta",
                            },
                        )
                    )

        # C3：仅当 node/leaf 显式 table_hints（无默认公式）
        # 预留：当前不从 object_key 猜表

        # C6 LLM：默认关；开启时仍须有可追溯 source_ref（本实现不内置模型调用）
        _ = enable_llm
    except Exception:  # noqa: BLE001 — Agent 侧吞异常
        return proposals
    return proposals


__all__ = ["run_proposer"]

# -*- coding: utf-8 -*-
"""
单元适配器注册表。

作用：kind → Adapter；开闭扩展，禁止 reverse_jobs 巨型分支。
summary：能力单元插件索引。
problem：避免 Job 与具体 FormOperation 强耦合。
usage：get_adapter("form_operation")
"""
from __future__ import annotations

from typing import Any

from app.features.projects.unit_adapters.flow_chain import FlowChainAdapter
from app.features.projects.unit_adapters.form_operation import FormOperationAdapter
from app.features.projects.unit_adapters.lookup_eq import LookupEqAdapter
from app.features.projects.unit_adapters.types import UnitAdapter

_REGISTRY: dict[str, UnitAdapter] = {
    LookupEqAdapter.kind: LookupEqAdapter(),
    FormOperationAdapter.kind: FormOperationAdapter(),
    FlowChainAdapter.kind: FlowChainAdapter(),
}

# 登记说明（人读 · 对齐注册表注释精神）
ADAPTER_SPECS: list[dict[str, str]] = [
    {
        "name": "lookup_eq",
        "summary": "叶壳只读查询标记",
        "problem": "复用 write_mvc，避免重复包",
        "usage": "get_adapter('lookup_eq')",
    },
    {
        "name": "form_operation",
        "summary": "并列 FormOperation 可执行包（noop/local_replay/http_session）",
        "problem": "parallel_actions 须独立落盘且有证据方可 unit_verified",
        "usage": "get_adapter('form_operation')",
    },
    {
        "name": "flow_chain",
        "summary": "业务流主链/子链可执行编排",
        "problem": "inject 主链与 M3 多链须进 R5 单元管线并可 execute",
        "usage": "get_adapter('flow_chain')",
    },
]


def get_adapter(kind: str) -> UnitAdapter | None:
    """功能：按 kind 取适配器；未知返回 None。"""
    return _REGISTRY.get(str(kind or "").strip())


def list_adapter_kinds() -> list[str]:
    """功能：已注册 kind 列表。"""
    return sorted(_REGISTRY.keys())


def run_unit_pipeline(unit: dict[str, Any], ctx: Any) -> dict[str, Any]:
    """
    功能：generate+verify 一次；未知 kind → unit_blocked。
    上游：run_r5；下游：units_summary。
    """
    kind = str(unit.get("kind") or "")
    uid = str(unit.get("unit_id") or "")
    adapter = get_adapter(kind)
    if adapter is None:
        return {
            "unit_id": uid,
            "kind": kind,
            "status": "unit_blocked",
            "reasons": [f"adapter_unimplemented:{kind}"],
            "ok": False,
        }
    gen = adapter.generate(unit, ctx)
    ver = adapter.verify(unit, ctx)
    # 以 generate 落盘为准；verify 反映就绪
    status = gen.status
    if gen.status == "unit_verified" and not ver.ok:
        status = ver.status
    reasons = list(gen.reasons)
    for r in ver.reasons:
        if r not in reasons:
            reasons.append(r)
    unit["status"] = status
    unit["reasons"] = reasons
    return {
        "unit_id": uid,
        "kind": kind,
        "status": status,
        "reasons": reasons,
        "ok": bool(gen.ok) and status != "missing",
        "package_rel": str((gen.detail or {}).get("package_rel") or unit.get("package_rel") or ""),
    }

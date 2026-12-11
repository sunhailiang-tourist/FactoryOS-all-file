# -*- coding: utf-8 -*-
"""
lookup_eq 适配器。

作用：确认叶壳 R5/代码包 已由 write_mvc 生成（本适配器不重复写 MVC）。
summary：只读 ExecuteBillQuery 叶壳核验标记。
problem：避免把 lookup 再复制一份进 units/。
usage：get_adapter("lookup_eq").generate(unit, ctx)
"""
from __future__ import annotations

from typing import Any

from app.features.projects.unit_adapters.types import (
    UnitCodegenContext,
    UnitGenerateResult,
    UnitVerifyResult,
)


class LookupEqAdapter:
    """叶壳 lookup 标记器。"""

    kind = "lookup_eq"

    def generate(self, unit: dict[str, Any], ctx: UnitCodegenContext) -> UnitGenerateResult:
        uid = str(unit.get("unit_id") or "")
        ok = (ctx.code_dir / "index.py").is_file() and (ctx.code_dir / "register.json").is_file()
        reasons = [] if ok else ["lookup_package_missing"]
        return UnitGenerateResult(
            unit_id=uid,
            ok=ok,
            status="unit_verified" if ok else "unit_blocked",
            package_dir=ctx.code_dir if ok else None,
            reasons=reasons,
            detail={"package_rel": "R5/代码包/"},
        )

    def verify(self, unit: dict[str, Any], ctx: UnitCodegenContext) -> UnitVerifyResult:
        uid = str(unit.get("unit_id") or "")
        ok = (ctx.code_dir / "index.py").is_file()
        return UnitVerifyResult(
            unit_id=uid,
            ok=ok,
            status="unit_verified" if ok else "unit_blocked",
            reasons=[] if ok else ["lookup_package_missing"],
        )

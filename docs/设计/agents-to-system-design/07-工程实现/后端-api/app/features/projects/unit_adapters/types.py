# -*- coding: utf-8 -*-
"""
单元适配器 DTO。

作用：generate/verify 入出参；禁止 Adapter 写 Job 库。
上游：registry；下游：各 kind 适配器。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol


@dataclass
class UnitCodegenContext:
    """生成上下文（只读路径与叶壳）。"""

    leaf_dir: Path
    r5_dir: Path
    code_dir: Path
    form_id: str
    capability_id: str
    field_keys: list[str] = field(default_factory=list)


@dataclass
class UnitGenerateResult:
    """生成结果。"""

    unit_id: str
    ok: bool
    status: str
    package_dir: Path | None
    reasons: list[str] = field(default_factory=list)
    detail: dict[str, Any] = field(default_factory=dict)


@dataclass
class UnitVerifyResult:
    """核验结果。"""

    unit_id: str
    ok: bool
    status: str
    reasons: list[str] = field(default_factory=list)


class UnitAdapter(Protocol):
    """适配器协议：按 kind 独立实现。"""

    kind: str

    def generate(self, unit: dict[str, Any], ctx: UnitCodegenContext) -> UnitGenerateResult:
        """功能：写出单元包或标记叶壳。"""

    def verify(self, unit: dict[str, Any], ctx: UnitCodegenContext) -> UnitVerifyResult:
        """功能：核验单元；无证据不得假绿。"""

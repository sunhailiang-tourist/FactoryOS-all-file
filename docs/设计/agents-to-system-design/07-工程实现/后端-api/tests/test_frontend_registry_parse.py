"""
S8 补充：解析 registry.ts 强制四字段与 IA 条数（含 V1 项目域 + 先验资料台）。
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REG = ROOT / "07-工程实现" / "前端-web" / "src" / "platform" / "registry.ts"

REQUIRED_FIELDS = (
    "id",
    "summary",
    "problem",
    "usage",
    "routePrefix",
    "menuLabel",
    "roles",
    "order",
    "inMenu",
)


def test_each_registry_block_has_required_fields():
    text = REG.read_text(encoding="utf-8")
    # 粗切每个 { id: ... } 对象（足够做门禁，非完整 TS parser）
    blocks = re.findall(r"\{\s*id:\s*\"[^\"]+\"[\s\S]*?\n\s*\},", text)
    assert len(blocks) == 22, f"registry 对象块须 22（含先验资料台/仓库等），实际 {len(blocks)}"
    for b in blocks:
        for f in REQUIRED_FIELDS:
            assert re.search(rf"\b{f}\s*:", b), f"缺字段 {f} in {b[:80]}"

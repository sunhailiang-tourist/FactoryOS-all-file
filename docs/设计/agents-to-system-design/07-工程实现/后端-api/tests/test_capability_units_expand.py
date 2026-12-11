"""
方案 B：capability_units 展开对账（业务员列表 9 并列夹具）。
"""
from __future__ import annotations

import json
from pathlib import Path

from app.features.projects.capability_units import (
    expand_capability_units,
    reconcile_units_processed,
    write_capability_units,
)


def test_expand_from_checked_actions_nine_parallel(tmp_path: Path) -> None:
    r1 = tmp_path / "R1"
    r1.mkdir()
    parallel = [
        {"id": "Save", "title": "保存"},
        {"id": "ExportData", "title": "引出"},
        {"id": "Export", "title": "导出"},
        {"id": "c93da0cd-f2f2-4721-b665-0eec3a4d0734", "title": "新增分录单据体"},
        {"id": "0b090a33-c2e4-4be8-a19e-74f206608cae", "title": "删除分录单据体"},
        {"id": "DeleteSubEntry", "title": "删除子单据体分录"},
        {"id": "NewSubEntry", "title": "新增子单据体分录"},
        {"id": "Delete", "title": "删除(空操作)"},
        {"id": "BatchAddGroup", "title": "批量添加业务组（空操作）"},
    ]
    (r1 / "checked_actions.json").write_text(
        json.dumps(
            {
                "injectable": False,
                "status": "not_applicable",
                "verify": {"last_result": "pass", "reasons": ["no_bill_lifecycle"]},
                "parallel_actions": parallel,
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    out = expand_capability_units(
        r1,
        form_id="BD_OPERATOR",
        node_id="07ea5a66-aaa9-4772-a7a3-0fe83d333b7d",
        verb="lookup_bd_operator",
    )
    write_capability_units(r1, out)
    units = out["units"]
    assert out["summary"]["total"] == 10  # 9 form_op + 1 lookup
    kinds = [u["kind"] for u in units]
    assert kinds.count("lookup_eq") == 1
    assert kinds.count("form_operation") == 9
    op_ids = {u["op_id"] for u in units if u["kind"] == "form_operation"}
    assert op_ids == {p["id"] for p in parallel}
    noop_units = [u for u in units if u.get("noop_allowed")]
    assert len(noop_units) == 2
    assert (r1 / "capability_units.json").is_file()


def test_reconcile_detects_silent_drop() -> None:
    units = [{"unit_id": "u.a.1"}, {"unit_id": "u.a.2"}]
    assert reconcile_units_processed(units, {"u.a.1", "u.a.2"}) == []
    dropped = reconcile_units_processed(units, {"u.a.1"})
    assert dropped and dropped[0].startswith("units_silent_drop:")
    assert "u.a.2" in dropped[0]


def test_expand_lookup_only_when_no_parallel(tmp_path: Path) -> None:
    r1 = tmp_path / "R1"
    r1.mkdir()
    out = expand_capability_units(r1, form_id="SAL_SaleOrder", node_id="n1", verb="lookup")
    assert out["summary"]["total"] == 1
    assert out["units"][0]["kind"] == "lookup_eq"

"""
unit_evidence 绑定 + M3 多链拆分。
"""
from __future__ import annotations

import json
from pathlib import Path

from adapters.function_profile.business_flow import iter_linear_chain_components
from app.features.projects.capability_units import expand_capability_units
from app.features.projects.unit_evidence import bind_units_evidence, is_noop_title


def test_noop_title_detect() -> None:
    assert is_noop_title("删除(空操作)")
    assert is_noop_title("批量添加业务组（空操作）")
    assert not is_noop_title("保存")


def test_bind_noop_and_bindings_json(tmp_path: Path) -> None:
    r1 = tmp_path / "R1"
    r1.mkdir()
    (r1 / "unit_bindings.json").write_text(
        json.dumps(
            {
                "bindings": [
                    {
                        "op_id": "Save",
                        "gold_samples": 1,
                        "api_binding": {
                            "mode": "local_replay",
                            "path": "/k3cloud/mock/Save",
                            "recorded_response": {"ok": True},
                        },
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    units = [
        {
            "kind": "lookup_eq",
            "op_id": "lookup",
            "title": "查询",
            "form_id": "BD_OPERATOR",
            "evidence": {},
        },
        {
            "kind": "form_operation",
            "op_id": "Delete",
            "title": "删除(空操作)",
            "form_id": "BD_OPERATOR",
            "evidence": {},
        },
        {
            "kind": "form_operation",
            "op_id": "Save",
            "title": "保存",
            "form_id": "BD_OPERATOR",
            "evidence": {},
        },
        {
            "kind": "form_operation",
            "op_id": "Export",
            "title": "导出",
            "form_id": "BD_OPERATOR",
            "evidence": {},
        },
    ]
    out = bind_units_evidence(r1, units)
    by_op = {u["op_id"]: u for u in out}
    assert by_op["lookup"]["evidence"]["api_binding"]["mode"] == "lookup_shell"
    assert by_op["Delete"]["evidence"]["api_binding"]["mode"] == "noop"
    assert by_op["Save"]["evidence"]["api_binding"]["mode"] == "local_replay"
    assert by_op["Export"]["evidence"].get("api_binding") is None


def test_iter_linear_chain_components_splits_disjoint() -> None:
    edges = [
        {"from": "A", "to": "B"},
        {"from": "B", "to": "C"},
        {"from": "X", "to": "Y"},
    ]
    comps = iter_linear_chain_components(edges)
    assert len(comps) == 2
    sizes = sorted(len(c) for c in comps)
    assert sizes == [1, 2]


def test_expand_m3_multi_chain_with_checked(tmp_path: Path) -> None:
    r1 = tmp_path / "R1"
    r1.mkdir()
    (r1 / "checked_actions.json").write_text(
        json.dumps(
            {
                "parallel_actions": [{"id": "Save", "title": "保存"}],
                "verify": {"last_result": "pass"},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (r1 / "business_flow.json").write_text(
        json.dumps(
            {
                "schema": "arw.business_flow.v1",
                "shape": "linear",
                "status": "verified",
                "coverage": "full",
                "verify": {"last_result": "pass"},
                "edges": [
                    {"from": "Draft", "to": "Submit"},
                    {"from": "Submit", "to": "Audit"},
                    {"from": "Open", "to": "Close"},
                ],
                "side_ops": [],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    out = expand_capability_units(r1, form_id="SAL_SaleOrder", node_id="n1", verb="flow")
    chains = [u for u in out["units"] if u["kind"] == "flow_chain"]
    assert len(chains) == 2
    assert all(u.get("morphology") == "M3_multi_chain" for u in chains)
    assert out["summary"]["total"] == 1 + 1 + 2  # lookup + Save + 2 chains

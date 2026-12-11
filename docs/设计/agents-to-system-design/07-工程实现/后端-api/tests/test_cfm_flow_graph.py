"""业务链路图谱投影单测。"""

from __future__ import annotations

from adapters.browser_use.cfm_pipeline import build_cfm_flow_graph


def test_flow_graph_marks_gap_run_nodes():
    prior = {
        "capabilities": [
            {
                "capability_id": "Save",
                "display": "保存",
                "role_in_flow": "main_chain",
                "scope": "leaf_business",
                "priority": "required",
            },
            {
                "capability_id": "Submit",
                "display": "提交",
                "role_in_flow": "main_chain",
                "scope": "leaf_business",
                "priority": "required",
            },
            {
                "capability_id": "Delete",
                "display": "删除",
                "role_in_flow": "side_op",
                "scope": "leaf_business",
                "priority": "required",
            },
        ],
        "edges": [{"from": "Save", "to": "Submit", "kind": "flow"}],
    }
    fmap = {
        "capabilities": [
            {"capability_id": "Save", "evidence": "verified_ok", "align_result": "sync"},
            {"capability_id": "Submit", "evidence": "verified_ok", "align_result": "sync"},
            {"capability_id": "Delete", "evidence": "hypothesized", "align_result": "prior_only"},
        ]
    }
    graph = build_cfm_flow_graph(
        prior_map=prior,
        function_map=fmap,
        gap_verdict={
            "items": [
                {"capability_id": "Submit", "verdict": "cleared"},
                {"capability_id": "Delete", "verdict": "confirmed_gap"},
            ]
        },
        open_gap_items=[{"capability_id": "Delete", "gap_id": "gap:Delete"}],
    )
    by_id = {n["capability_id"]: n for n in graph["nodes"]}
    assert by_id["Submit"]["from_gap_run"] is True
    assert by_id["Submit"]["badge_zh"] == "补跑新增"
    assert by_id["Save"]["status"] == "verified"
    assert by_id["Delete"]["status"] == "open_gap"
    assert graph["stats"]["from_gap_run"] == 1
    assert any(e["from"] == "Save" and e["to"] == "Submit" for e in graph["edges"])
    assert len(graph["lanes"]["main_chain"]) == 2

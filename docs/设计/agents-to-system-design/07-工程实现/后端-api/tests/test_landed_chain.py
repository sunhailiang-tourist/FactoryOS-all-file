"""
已落地链路的可重复全量脚本：抓目录 → 预核 → 编辑 → 核查 → 注入逆向。

只覆盖 ARW_DISCOVER_MODE=fixture。
discover_candidate_tree 在该模式下返回 _fixture_tree；
run_structure_precheck 在该模式下走 offline，XML 来自 _offline_fixture_xml。
不连金蝶活库。确保从 后端-api 目录执行：

    ./.venv/bin/python -m pytest tests/test_landed_chain.py -q
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from adapters.function_profile.business_flow import is_injectable
from app.main import app

_WEB = Path(__file__).resolve().parents[1].parent / "前端-web"
_CLEAR_FLOW = "已经改过的业务流程图会被清掉。"


def _client() -> TestClient:
    return TestClient(app)


def _headers() -> dict[str, str]:
    return {"X-Actor-Id": "actor_biz"}


def _ok(response) -> dict:
    body = response.json()
    assert body["code"] == "ARW_OK", body
    return body["data"]


def _flow(node: dict) -> dict:
    return ((node.get("structure") or {}).get("profile") or {}).get("business_flow") or {}


def _functions(data: dict) -> list[dict]:
    return [n for n in data["nodes"] if n.get("kind") == "function"]


def _by_name(nodes: list[dict], name: str) -> dict:
    return next(n for n in nodes if n.get("name") == name)


def test_landed_chain_fixture(monkeypatch):
    """夹具目录上的一整条已落地链路。断言都对应已读实现，不连活库。"""
    monkeypatch.setenv("ARW_DISCOVER_MODE", "fixture")
    monkeypatch.setattr(
        "app.features.projects.service.probe_web",
        lambda **kwargs: {
            "reachable": True,
            "latency_ms": 1,
            "credentials_present": True,
            "http_status": 200,
        },
    )
    with _client() as c:
        pid = _ok(
            c.post(
                "/api/v1/projects",
                headers=_headers(),
                json={
                    "name": "已落地链路",
                    "system_label": "金蝶云星空-演示",
                    "web_url": "http://58.210.201.106:8090/k3cloud",
                    "web_user": "u",
                    "web_password": "p",
                    "sql_host": "127.0.0.1",
                    "sql_port": 1433,
                    "sql_user": "ro",
                    "sql_password": "ro",
                    "sql_database": "AIS",
                    "skip_live_sql": True,
                },
            )
        )["id"]

        discovered = _ok(c.post(f"/api/v1/projects/{pid}/discover", headers=_headers()))
        functions = _functions(discovered)
        assert {n["name"] for n in functions} == {
            "销售订单成交价回查",
            "销售订单（同 FormId 别名菜单）",
            "价目表最新价（存疑）",
        }
        primary = _by_name(functions, "销售订单成交价回查")
        alias = _by_name(functions, "销售订单（同 FormId 别名菜单）")
        suspect = _by_name(functions, "价目表最新价（存疑）")
        assert primary["inputs"]["form_id"] == alias["inputs"]["form_id"] == "SAL_SaleOrder"
        assert primary["confuse_with"] == "fixture only"
        assert primary["verb"] == "lookup_deal_price"
        assert primary["closed_loop"] is False
        assert primary["candidate_closed_loop"] is True
        assert len(primary["gold_samples"]) == 3
        assert alias["gold_samples"] == []
        assert suspect["status"] == "suspect"
        assert not (suspect.get("inputs") or {}).get("form_id")
        assert primary.get("sop_grade") in (None, "", "catalog_only")

        blocked = c.post(f"/api/v1/projects/{pid}/nodes/{primary['id']}/reverse", headers=_headers())
        assert blocked.json()["code"] == "ARW_GATE_BLOCKED"

        pre = _ok(c.post(f"/api/v1/projects/{pid}/catalog/structure-precheck", headers=_headers(), json={}))
        assert pre["scope"] == "project"
        summary = _ok(c.get(f"/api/v1/projects/{pid}/map/summary"))
        assert summary["dedupe_policy"] == "form_id_within_module"
        assert summary["catalog_phase"] == "structure_prechecked"
        assert summary["totals"]["menu_leaves"] == 3
        assert summary["totals"]["sop_ready"] == 1
        assert summary["totals"]["sop_ready_leaves"] == 2
        assert summary["totals"]["blocked"] == 1
        assert summary["totals"]["blocked_leaves"] == 1

        mapped = _functions(_ok(c.get(f"/api/v1/projects/{pid}/map")))
        primary = _by_name(mapped, "销售订单成交价回查")
        alias = _by_name(mapped, "销售订单（同 FormId 别名菜单）")
        suspect = _by_name(mapped, "价目表最新价（存疑）")
        assert suspect["sop_grade"] == "blocked"
        assert suspect["status"] == "suspect"
        for leaf in (primary, alias):
            flow = _flow(leaf)
            assert flow["schema"] == "arw.business_flow.v1"
            assert flow["shape"] == "linear"
            assert flow["coverage"] == "full"
            assert flow["status"] == "verified"
            assert flow["verify"]["last_result"] == "pass"
            assert "confirmed_by" not in flow["verify"]
            assert [(e["from"], e["to"]) for e in flow["edges"]] == [("op:Save", "op:Submit")]
            assert {n["id"] for n in flow["nodes"]} == {"op:Save", "op:Submit"}
            assert flow["side_ops"] == []
            assert is_injectable(flow)
            assert (leaf.get("structure") or {}).get("profile", {}).get("classify", {}).get("kind") == "bill"

        denied = c.post(f"/api/v1/projects/{pid}/nodes/{suspect['id']}/standby", headers=_headers())
        assert denied.json()["code"] == "ARW_GATE_BLOCKED"

        patched = _ok(
            c.patch(
                f"/api/v1/projects/{pid}/map/nodes/{primary['id']}",
                headers=_headers(),
                json={"closed_loop": True},
            )
        )
        assert patched["closed_loop"] is True

        stood = _ok(c.post(f"/api/v1/projects/{pid}/nodes/{primary['id']}/standby", headers=_headers()))
        assert stood["lifecycle"] == "standby"
        rev = _ok(c.post(f"/api/v1/projects/{pid}/nodes/{primary['id']}/reverse", headers=_headers()))
        assert rev["status"] == "needs_human"
        result = rev["result"]
        assert "business_flow" in result["artifacts"]
        assert "flow_absent_or_unverified" not in result["blockers"]
        assert "field_keys_mismatch" in result["blockers"]
        assert result["compare_notice"] == "字段和黄金对照不一致，没有写执行策略"
        # 方案 A：R1 结果必须带裁决对象（前端预填），不仅是文件路径
        assert isinstance(result.get("adjudication"), dict)
        assert result["adjudication"].get("authoritative") is None
        assert result["adjudication"].get("candidate", {}).get("form_id") == "SAL_SaleOrder"
        assert any(
            isinstance(item, dict) and item.get("hint") == "fixture only"
            for item in (result["adjudication"].get("banned_sources") or [])
        )
        job_snap = _ok(c.get(f"/api/v1/projects/jobs/{rev['job_id']}", headers=_headers()))
        assert isinstance((job_snap.get("result") or {}).get("adjudication"), dict)
        evidence = Path(result["evidence_dir"])
        assert not (evidence / "执行策略.md").is_file()
        injected = json.loads((evidence / "business_flow.json").read_text(encoding="utf-8"))
        assert is_injectable(injected)
        notes = (evidence / "notes.md").read_text(encoding="utf-8")
        assert "顺序：保存 → 提交" in notes
        assert "并列功能：" not in notes.split("## 待人补全", 1)[0]

        adj = _ok(
            c.post(
                f"/api/v1/projects/jobs/{rev['job_id']}/adjudicate",
                headers=_headers(),
                json={
                    "form_id": "SAL_SaleOrder",
                    "field_keys": ["FBillNo"],
                    "banned_sources": ["价目表最新价"],
                    "confirm_authoritative": True,
                },
            )
        )
        assert adj["status"] == "needs_human"
        assert adj["result"].get("phase") == "r2_adjudicated"
        assert isinstance(adj["result"].get("adjudication"), dict)
        assert adj["result"]["adjudication"].get("authoritative") is True
        adjudication = json.loads(
            (evidence.parent / "R2" / "source_adjudication.json").read_text(encoding="utf-8")
        )
        assert adjudication["candidate"]["form_id"] == "SAL_SaleOrder"
        assert adjudication["authoritative"] is True
        strings = [item for item in adjudication["banned_sources"] if isinstance(item, str)]
        hints = [item for item in adjudication["banned_sources"] if isinstance(item, dict)]
        assert strings == ["价目表最新价"]
        assert hints == [{"hint": "fixture only", "reason": "HITL 易混说明（待人写成明确 FormId）"}]
        assert "保存" not in strings and "提交" not in strings

        adv = _ok(c.post(f"/api/v1/projects/jobs/{rev['job_id']}/advance", headers=_headers()))
        assert adv["status"] == "needs_human"
        assert adv["result"]["phase"] == "strategy_not_ready"
        assert "capability_path" not in adv["result"]
        assert not (evidence / "执行策略.md").is_file()

        edited = _ok(
            c.put(
                f"/api/v1/projects/{pid}/nodes/{primary['id']}/flow",
                headers=_headers(),
                json={"shape": "linear", "coverage": "full", "nodes": [], "edges": [], "side_ops": []},
            )
        )
        edited_flow = _flow(edited)
        assert edited_flow["status"] == "human_edited"
        assert edited_flow["verify"]["last_result"] == "pending"
        assert edited_flow["verify"]["checked_at"] is None
        stale = _ok(c.post(f"/api/v1/projects/{pid}/nodes/{primary['id']}/reverse", headers=_headers()))
        assert stale["status"] == "needs_human"
        assert "flow_not_reverified" not in stale["result"]["blockers"]
        assert stale["result"]["flow_notice"] == "人工修改未带入，逆向按原策略继续"
        assert "business_flow" not in stale["result"]["artifacts"]
        stale_dir = Path(stale["result"]["evidence_dir"])
        assert not (stale_dir / "business_flow.json").is_file()
        assert not (stale_dir / "checked_actions.json").is_file()
        brought = _ok(
            c.post(
                f"/api/v1/projects/{pid}/nodes/{primary['id']}/reverse",
                headers=_headers(),
                json={"include_edited_flow": True},
            )
        )
        ref_path = Path(brought["result"]["evidence_dir"]) / "business_flow_reference.json"
        reference = json.loads(ref_path.read_text(encoding="utf-8"))
        assert reference["injectable"] is False
        assert reference["role"] == "reference"
        assert "business_flow" not in brought["result"]["artifacts"]
        assert not (Path(brought["result"]["evidence_dir"]) / "business_flow.json").is_file()

        _ok(
            c.put(
                f"/api/v1/projects/{pid}/nodes/{primary['id']}/flow",
                headers=_headers(),
                json={
                    "shape": "no_bill_flow",
                    "coverage": "full",
                    "nodes": [],
                    "edges": [],
                    "side_ops": [{"id": "Save", "name": "保存"}],
                },
            )
        )
        verified = _ok(
            c.post(
                f"/api/v1/projects/{pid}/nodes/{primary['id']}/flow/verify",
                headers=_headers(),
                json={},
            )
        )
        checked = verified["business_flow"]
        assert checked["status"] == "not_applicable"
        assert checked["verify"]["last_result"] == "pass"
        assert checked["verify"]["reasons"] == ["no_bill_lifecycle"]
        assert checked["verify"]["confirmed_by"] == "human"
        assert verified["injectable"] is False
        assert not is_injectable(checked)
        noted = _ok(c.post(f"/api/v1/projects/{pid}/nodes/{primary['id']}/reverse", headers=_headers()))
        assert "business_flow" not in noted["result"]["artifacts"]
        assert "flow_absent_or_unverified" not in noted["result"]["blockers"]
        note_dir = Path(noted["result"]["evidence_dir"])
        payload = json.loads((note_dir / "checked_actions.json").read_text(encoding="utf-8"))
        assert payload["injectable"] is False
        assert payload["parallel_actions"] == [{"id": "Save", "title": "保存"}]
        assert "没有单据顺序" in (note_dir / "notes.md").read_text(encoding="utf-8")
        assert not (note_dir / "business_flow.json").is_file()

        from app.platform.sqlite_meta import connect

        conn = connect()
        try:
            row = conn.execute("SELECT structure_json FROM map_nodes WHERE id=?", (alias["id"],)).fetchone()
            structure = json.loads(row["structure_json"])
            structure["profile"]["business_flow"].pop("shape", None)
            structure["profile"]["business_flow"].pop("coverage", None)
            conn.execute(
                "UPDATE map_nodes SET structure_json=? WHERE id=?",
                (json.dumps(structure, ensure_ascii=False), alias["id"]),
            )
            conn.commit()
        finally:
            conn.close()
        blank = _ok(
            c.put(
                f"/api/v1/projects/{pid}/nodes/{alias['id']}/flow",
                headers=_headers(),
                json={"nodes": [], "edges": [], "side_ops": []},
            )
        )
        blank_flow = _flow(blank)
        assert "shape" not in blank_flow
        assert "coverage" not in blank_flow
        assert blank_flow["status"] == "human_edited"

        _ok(
            c.put(
                f"/api/v1/projects/{pid}/nodes/{alias['id']}/flow",
                headers=_headers(),
                json={
                    "shape": "no_bill_flow",
                    "coverage": "full",
                    "nodes": [{"id": "op:AliasOnly", "title": "仅别名菜单", "origin": "human"}],
                    "edges": [],
                    "side_ops": [],
                },
            )
        )
        again = _ok(c.post(f"/api/v1/projects/{pid}/discover", headers=_headers()))
        assert again["discover_meta"]["precheck_restored_leaves"] >= 1
        restored = _functions(again)
        primary_r = _by_name(restored, "销售订单成交价回查")
        alias_r = _by_name(restored, "销售订单（同 FormId 别名菜单）")
        suspect_r = _by_name(restored, "价目表最新价（存疑）")
        assert primary_r["sop_grade"] == alias_r["sop_grade"] == "sop_ready"
        # 快照在 form_id 为空时 continue，无 FormId 的阻断等级不会被回贴。
        assert suspect_r["sop_grade"] == "catalog_only"
        assert suspect_r["status"] == "suspect"
        assert any(n.get("title") == "仅别名菜单" for n in _flow(alias_r).get("nodes") or [])
        assert not any(n.get("title") == "仅别名菜单" for n in _flow(primary_r).get("nodes") or [])
        assert _flow(primary_r)["verify"]["confirmed_by"] == "human"

        kept = _ok(
            c.post(
                f"/api/v1/projects/{pid}/catalog/structure-precheck",
                headers=_headers(),
                json={"function_id": suspect_r["id"]},
            )
        )
        assert kept["scope"] == "function"
        assert kept["functions"] == 1
        after_fn = _functions(_ok(c.get(f"/api/v1/projects/{pid}/map")))
        assert any(n.get("title") == "仅别名菜单" for n in _flow(_by_name(after_fn, "销售订单（同 FormId 别名菜单）")).get("nodes") or [])

        module_id = next(n["id"] for n in again["nodes"] if n.get("kind") == "module" and n.get("name") == "销售管理")
        module_pre = _ok(
            c.post(
                f"/api/v1/projects/{pid}/catalog/structure-precheck",
                headers=_headers(),
                json={"module_id": module_id},
            )
        )
        assert module_pre["scope"] == "module"
        after_mod = _functions(_ok(c.get(f"/api/v1/projects/{pid}/map")))
        rebuilt = _flow(_by_name(after_mod, "销售订单（同 FormId 别名菜单）"))
        assert not any(n.get("title") == "仅别名菜单" for n in rebuilt.get("nodes") or [])
        assert [(e["from"], e["to"]) for e in rebuilt["edges"]] == [("op:Save", "op:Submit")]
        assert rebuilt["status"] == "verified"
        assert "confirmed_by" not in rebuilt["verify"]
        assert _by_name(after_mod, "价目表最新价（存疑）")["sop_grade"] == "blocked"


def test_landed_ui_copy_is_in_source():
    """确认文案和保存/芯片规则以当前源码为准。这里不启动浏览器。"""
    page = (_WEB / "src/modules/projects/pages/MapPage.tsx").read_text(encoding="utf-8")
    diagram = (_WEB / "src/modules/projects/map/BusinessFlowDiagram.tsx").read_text(encoding="utf-8")
    assert page.count(_CLEAR_FLOW) == 3
    assert "runEnsure({ quiet: true })" not in diagram
    assert 'shape: current?.shape || "linear"' not in diagram
    assert 'coverage: current?.coverage || "full"' not in diagram
    assert "无顺序 · 不能注入" in diagram
    assert "无单据主链" in diagram
    assert "待核查" in diagram
    assert "带上你改过的业务流程图？" in page


def test_select_reverse_flow_keeps_default_and_asks_for_edits():
    """没保存过的默认图自动带入；人工修改须显式确认；驳回和核查失败不带。"""
    from app.features.projects.reverse_jobs import _select_reverse_flow

    draft = {
        "status": "draft",
        "shape": "nodes_only",
        "edges": [],
        "verify": {"last_result": "pending"},
    }
    older = {
        "schema": "arw.business_flow.v1",
        "shape": "linear",
        "coverage": "full",
        "status": "verified",
        "edges": [{"from": "op:Save", "to": "op:Submit"}],
        "verify": {"last_result": "pass"},
    }
    chosen, mode, source = _select_reverse_flow(draft, older)
    assert chosen is draft
    assert mode == "reference"
    assert source == "live"

    chosen, mode, source = _select_reverse_flow(older, None)
    assert chosen is older
    assert mode == "inject"
    assert source == "live"

    assert _select_reverse_flow({"status": "rejected", "verify": {}}, older)[1] == "flow_not_reverified"
    assert _select_reverse_flow({"status": "draft", "verify": {"last_result": "fail"}}, older)[1] == "flow_not_reverified"

    edited = {"status": "human_edited", "edges": [], "verify": {"last_result": "pending"}}
    assert _select_reverse_flow(edited, older)[1] == "edited_flow_declined"
    chosen, mode, source = _select_reverse_flow(edited, older, include_edited_flow=True)
    assert chosen is edited
    assert mode == "reference"
    assert source == "live"
    assert _select_reverse_flow(None, None)[1] == "flow_absent"

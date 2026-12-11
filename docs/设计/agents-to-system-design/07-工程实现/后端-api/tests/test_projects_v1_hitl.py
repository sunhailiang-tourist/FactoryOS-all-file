"""
产品：项目双验通 · 独立 SOP 预核 · 待命门禁 · 禁假逆向（GWT）。
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


def _client():
    return TestClient(app)


def _headers():
    return {"X-Actor-Id": "actor_biz"}


def _create_fixture_project(c, name: str = "试金石-SOP") -> str:
    created = c.post(
        "/api/v1/projects",
        headers=_headers(),
        json={
            "name": name,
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
    assert created.json()["code"] == "ARW_OK"
    return created.json()["data"]["id"]


def test_gwt_structure_sop_dedupe_standby_and_no_fake_reverse(monkeypatch):
    """
    Given fixture 目录（同 FormId 两菜单）
    When 结构预核 → sop_ready 模块内去重=1；未预核升待命 → GATE；预核+闭环后升待命；逆向 → needs_human Job
    """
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
        pid = _create_fixture_project(c)

        disc = c.post(f"/api/v1/projects/{pid}/discover", headers=_headers())
        assert disc.json()["code"] == "ARW_OK"
        nodes = disc.json()["data"]["nodes"]
        # 优先带 ≥3 金样的闭环叶（R3/R4）；否则退回任意 FormId 叶
        leaf = next(
            (
                n
                for n in nodes
                if n["kind"] == "function"
                and n.get("inputs", {}).get("form_id")
                and len(n.get("gold_samples") or []) >= 3
            ),
            None,
        )
        if leaf is None:
            leaf = next(
                n for n in nodes if n["kind"] == "function" and n.get("inputs", {}).get("form_id")
            )
        assert leaf.get("lifecycle") == "draft"

        # 未结构预核 → 升待命 GATE
        patch = c.patch(
            f"/api/v1/projects/{pid}/map/nodes/{leaf['id']}",
            headers=_headers(),
            json={"closed_loop": True, "verb": "lookup_deal_price", "status": "draft"},
        )
        assert patch.json()["code"] == "ARW_OK"
        blocked_st = c.post(
            f"/api/v1/projects/{pid}/nodes/{leaf['id']}/standby",
            headers=_headers(),
        )
        assert blocked_st.json()["code"] == "ARW_GATE_BLOCKED"

        pre = c.post(
            f"/api/v1/projects/{pid}/catalog/structure-precheck",
            headers=_headers(),
        )
        assert pre.json()["code"] == "ARW_OK"
        assert pre.json()["data"]["sop_ready"] >= 1

        summary = c.get(f"/api/v1/projects/{pid}/map/summary").json()["data"]
        assert summary["dedupe_policy"] == "form_id_within_module"
        sales = next(m for m in summary["modules"] if m["module_name"] == "销售管理")
        # 两菜单同 FormId → 独立 SOP = 1
        assert sales["menu_leaves"] >= 2
        assert sales["sop_ready"] == 1
        assert summary["totals"]["sop_ready"] >= 1

        mods = c.get(
            f"/api/v1/projects/{pid}/map/modules/{sales['module_id']}/functions"
        )
        assert mods.json()["code"] == "ARW_OK"
        assert mods.json()["data"]["count"] >= 2

        # 清存疑
        for n in c.get(f"/api/v1/projects/{pid}/map").json()["data"]["nodes"]:
            if n.get("status") == "suspect":
                c.patch(
                    f"/api/v1/projects/{pid}/map/nodes/{n['id']}",
                    headers=_headers(),
                    json={"status": "rejected"},
                )

        leaf2 = next(
            n
            for n in c.get(f"/api/v1/projects/{pid}/map").json()["data"]["nodes"]
            if n["id"] == leaf["id"]
        )
        assert leaf2.get("sop_grade") == "sop_ready"
        profile = (leaf2.get("structure") or {}).get("profile") or {}
        assert profile.get("schema") == "arw.function_profile.v1"
        assert (profile.get("blurb") or {}).get("mode") == "deterministic_template"
        assert (profile.get("identity") or {}).get("form_id")
        flow = profile.get("business_flow") or {}
        assert flow.get("schema") == "arw.business_flow.v1"
        # fixture XML 含 Save/Submit → 可自动 verified（确定性，非 LLM）
        assert flow.get("status") in ("verified", "draft", "rejected")

        st = c.post(
            f"/api/v1/projects/{pid}/nodes/{leaf['id']}/standby",
            headers=_headers(),
        )
        assert st.json()["code"] == "ARW_OK"
        assert st.json()["data"]["lifecycle"] == "standby"

        rev = c.post(
            f"/api/v1/projects/{pid}/nodes/{leaf['id']}/reverse",
            headers=_headers(),
        )
        # 已待命 → R0–R1 建 Job；无黄金不得 succeeded
        assert rev.json()["code"] == "ARW_OK"
        rev_data = rev.json()["data"]
        assert rev_data.get("job_id")
        assert rev_data.get("status") == "needs_human"
        assert rev_data.get("status") != "succeeded"
        job_id = rev_data["job_id"]
        job = c.get(f"/api/v1/projects/jobs/{job_id}", headers=_headers())
        assert job.json()["code"] == "ARW_OK"
        assert job.json()["data"]["status"] == "needs_human"
        # 注入：fixture 流若 verified，R1 artifacts 应含 business_flow
        rev_result = rev_data.get("result") or {}
        arts = rev_result.get("artifacts") or {}
        if flow.get("status") == "verified":
            assert arts.get("business_flow")
            assert "flow_absent_or_unverified" not in (rev_result.get("blockers") or [])
        # 方案 A：R1 必须把裁决对象放进 Job JSON
        assert isinstance(rev_result.get("adjudication"), dict)
        assert rev_result["adjudication"].get("authoritative") is None

        # R2 真源裁决 → R3/R4 能力树（项目/模块/功能）；仍禁止 succeeded
        form_id = (leaf.get("inputs") or {}).get("form_id") or "SAL_SaleOrder"
        adj = c.post(
            f"/api/v1/projects/jobs/{job_id}/adjudicate",
            headers=_headers(),
            json={
                "form_id": form_id,
                "field_keys": ["FBillNo", "FDealPrice"],
                "banned_sources": ["价目表最新价"],
                "confirm_authoritative": True,
            },
        )
        assert adj.json()["code"] == "ARW_OK"
        assert adj.json()["data"]["status"] == "needs_human"
        assert adj.json()["data"]["result"].get("phase") == "r2_adjudicated"
        evidence = Path(str(rev_result.get("evidence_dir") or ""))
        adjudication = json.loads(
            (evidence.parent / "R2" / "source_adjudication.json").read_text(encoding="utf-8")
        )
        assert adjudication.get("candidate", {}).get("form_id") == form_id
        banned = adjudication.get("banned_sources") or []
        assert any(isinstance(item, dict) and item.get("hint") == "fixture only" for item in banned)
        assert "价目表最新价" in banned
        notes = (evidence / "notes.md").read_text(encoding="utf-8")
        if (evidence / "business_flow.json").is_file():
            assert "顺序：" in notes
            side_names = [s.get("name") for s in (flow.get("side_ops") or []) if isinstance(s, dict)]
            assert not any(name and name in banned for name in side_names)

        adv = c.post(
            f"/api/v1/projects/jobs/{job_id}/advance",
            headers=_headers(),
        )
        assert adv.json()["code"] == "ARW_OK"
        adv_data = adv.json()["data"]
        assert adv_data.get("status") == "needs_human"
        assert adv_data.get("status") != "succeeded"
        result = adv_data.get("result") or {}
        assert result.get("phase") == "strategy_not_ready"
        assert not result.get("capability_path")
        assert not (evidence / "执行策略.md").is_file()

        rea = c.post(f"/api/v1/projects/{pid}/catalog/rea-reach", headers=_headers())
        assert rea.json()["code"] == "ARW_OK"


def test_rediscover_restores_precheck_by_form_id(monkeypatch):
    """再抓取不得把已 L1 的 sop_grade 抹成全 0；按 FormId 恢复。"""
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
        pid = _create_fixture_project(c, "再抓取保预核")
        assert c.post(f"/api/v1/projects/{pid}/discover", headers=_headers()).json()["code"] == "ARW_OK"
        pre = c.post(f"/api/v1/projects/{pid}/catalog/structure-precheck", headers=_headers())
        assert pre.json()["code"] == "ARW_OK"
        assert pre.json()["data"]["sop_ready"] >= 1
        before = c.get(f"/api/v1/projects/{pid}/map/summary").json()["data"]
        assert before["totals"]["sop_ready"] >= 1
        assert before.get("precheck_needed") is False

        again = c.post(f"/api/v1/projects/{pid}/discover", headers=_headers())
        assert again.json()["code"] == "ARW_OK"
        meta = again.json()["data"].get("discover_meta") or {}
        assert meta.get("precheck_restored_leaves", 0) >= 1

        after = c.get(f"/api/v1/projects/{pid}/map/summary").json()["data"]
        assert after["totals"]["sop_ready"] >= 1
        assert after.get("catalog_phase") == "structure_prechecked"
        graded = [
            n
            for n in c.get(f"/api/v1/projects/{pid}/map").json()["data"]["nodes"]
            if n.get("kind") == "function" and n.get("sop_grade") == "sop_ready"
        ]
        assert graded


def _probe_ok(monkeypatch):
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


def test_rediscover_keeps_each_menu_flow_and_blank_shape(monkeypatch):
    """同 FormId 的另一个菜单不带走本菜单的图；缺类型时不补成 linear。"""
    _probe_ok(monkeypatch)
    with _client() as c:
        pid = _create_fixture_project(c, "菜单档案不串")
        assert c.post(f"/api/v1/projects/{pid}/discover", headers=_headers()).json()["code"] == "ARW_OK"
        assert c.post(f"/api/v1/projects/{pid}/catalog/structure-precheck", headers=_headers()).json()["code"] == "ARW_OK"
        nodes = [
            n
            for n in c.get(f"/api/v1/projects/{pid}/map").json()["data"]["nodes"]
            if n.get("kind") == "function" and (n.get("inputs") or {}).get("form_id") == "SAL_SaleOrder"
        ]
        primary = next(n for n in nodes if n["name"] == "销售订单成交价回查")
        alias = next(n for n in nodes if "别名" in n["name"])
        from app.platform.sqlite_meta import connect

        conn = connect()
        try:
            row = conn.execute("SELECT structure_json FROM map_nodes WHERE id=?", (primary["id"],)).fetchone()
            structure = json.loads(row["structure_json"])
            flow = structure["profile"]["business_flow"]
            flow.pop("shape", None)
            flow.pop("coverage", None)
            conn.execute(
                "UPDATE map_nodes SET structure_json=? WHERE id=?",
                (json.dumps(structure, ensure_ascii=False), primary["id"]),
            )
            conn.commit()
        finally:
            conn.close()
        saved = c.put(
            f"/api/v1/projects/{pid}/nodes/{primary['id']}/flow",
            headers=_headers(),
            json={"nodes": [], "edges": [], "side_ops": flow.get("side_ops") or []},
        )
        assert saved.json()["code"] == "ARW_OK"
        kept = (saved.json()["data"].get("structure") or {}).get("profile", {}).get("business_flow") or {}
        assert "shape" not in kept
        assert "coverage" not in kept
        marked = c.put(
            f"/api/v1/projects/{pid}/nodes/{primary['id']}/flow",
            headers=_headers(),
            json={
                "shape": "no_bill_flow",
                "coverage": "full",
                "nodes": [{"id": "op:MarkerOnly", "title": "仅本菜单标记", "origin": "human"}],
                "edges": [],
                "side_ops": [],
            },
        )
        assert marked.json()["code"] == "ARW_OK"
        again = c.post(f"/api/v1/projects/{pid}/discover", headers=_headers())
        assert again.json()["code"] == "ARW_OK"
        after = [
            n
            for n in c.get(f"/api/v1/projects/{pid}/map").json()["data"]["nodes"]
            if n.get("kind") == "function" and (n.get("inputs") or {}).get("form_id") == "SAL_SaleOrder"
        ]
        primary2 = next(n for n in after if n["name"] == "销售订单成交价回查")
        alias2 = next(n for n in after if "别名" in n["name"])
        assert primary2["sop_grade"] == "sop_ready"
        assert alias2["sop_grade"] == "sop_ready"
        primary_flow = ((primary2.get("structure") or {}).get("profile") or {}).get("business_flow") or {}
        alias_flow = ((alias2.get("structure") or {}).get("profile") or {}).get("business_flow") or {}
        assert any(n.get("title") == "仅本菜单标记" for n in primary_flow.get("nodes") or [])
        assert not any(n.get("title") == "仅本菜单标记" for n in alias_flow.get("nodes") or [])


def test_reverse_blocks_stale_snap_until_human_check(monkeypatch):
    """人改过的图不用旧待命包；人确认无顺序后只写说明，不写可注入业务流。"""
    _probe_ok(monkeypatch)
    with _client() as c:
        pid = _create_fixture_project(c, "核查选版")
        disc = c.post(f"/api/v1/projects/{pid}/discover", headers=_headers())
        leaf = next(
            n
            for n in disc.json()["data"]["nodes"]
            if n["kind"] == "function" and n["name"] == "销售订单成交价回查"
        )
        assert c.post(f"/api/v1/projects/{pid}/catalog/structure-precheck", headers=_headers()).json()["code"] == "ARW_OK"
        assert c.patch(
            f"/api/v1/projects/{pid}/map/nodes/{leaf['id']}",
            headers=_headers(),
            json={"closed_loop": True, "verb": "lookup_deal_price", "status": "draft"},
        ).json()["code"] == "ARW_OK"
        for n in c.get(f"/api/v1/projects/{pid}/map").json()["data"]["nodes"]:
            if n.get("status") == "suspect":
                c.patch(
                    f"/api/v1/projects/{pid}/map/nodes/{n['id']}",
                    headers=_headers(),
                    json={"status": "rejected"},
                )
        assert c.post(f"/api/v1/projects/{pid}/nodes/{leaf['id']}/standby", headers=_headers()).json()["code"] == "ARW_OK"
        fresh = next(
            n
            for n in c.get(f"/api/v1/projects/{pid}/map").json()["data"]["nodes"]
            if n["id"] == leaf["id"]
        )
        ops = ((fresh.get("structure") or {}).get("profile") or {}).get("ops") or []
        assert ops
        edited = c.put(
            f"/api/v1/projects/{pid}/nodes/{leaf['id']}/flow",
            headers=_headers(),
            json={"shape": "no_bill_flow", "coverage": "full", "nodes": [], "edges": [], "side_ops": []},
        )
        assert edited.json()["code"] == "ARW_OK"
        blocked = c.post(f"/api/v1/projects/{pid}/nodes/{leaf['id']}/reverse", headers=_headers()).json()
        assert blocked["code"] == "ARW_OK"
        blocked_result = blocked["data"]["result"]
        assert "flow_not_reverified" not in (blocked_result.get("blockers") or [])
        assert blocked_result.get("flow_notice") == "人工修改未带入，逆向按原策略继续"
        assert "business_flow" not in (blocked_result.get("artifacts") or {})
        blocked_dir = Path(blocked_result["evidence_dir"])
        assert not (blocked_dir / "business_flow.json").is_file()
        assert not (blocked_dir / "checked_actions.json").is_file()

        side = {"id": ops[0]["id"], "name": ops[0].get("name") or ops[0]["id"]}
        assert c.put(
            f"/api/v1/projects/{pid}/nodes/{leaf['id']}/flow",
            headers=_headers(),
            json={"shape": "no_bill_flow", "coverage": "full", "nodes": [], "edges": [], "side_ops": [side]},
        ).json()["code"] == "ARW_OK"
        verified = c.post(
            f"/api/v1/projects/{pid}/nodes/{leaf['id']}/flow/verify",
            headers=_headers(),
            json={},
        ).json()
        assert verified["code"] == "ARW_OK"
        checked_flow = verified["data"]["business_flow"]
        assert checked_flow["status"] == "not_applicable"
        assert checked_flow["verify"]["confirmed_by"] == "human"
        assert checked_flow["verify"]["reasons"] == ["no_bill_lifecycle"]
        assert verified["data"]["injectable"] is False
        opened = c.post(f"/api/v1/projects/{pid}/nodes/{leaf['id']}/reverse", headers=_headers()).json()
        assert opened["code"] == "ARW_OK"
        opened_result = opened["data"]["result"]
        assert "flow_absent_or_unverified" not in (opened_result.get("blockers") or [])
        assert "business_flow" not in (opened_result.get("artifacts") or {})
        note = json.loads((Path(opened_result["evidence_dir"]) / "checked_actions.json").read_text(encoding="utf-8"))
        assert note["injectable"] is False
        assert any(item["id"] == side["id"] for item in note["parallel_actions"])
        text = (Path(opened_result["evidence_dir"]) / "notes.md").read_text(encoding="utf-8")
        assert "没有单据顺序" in text


def test_probe_fail_does_not_create_project(monkeypatch):
    monkeypatch.setattr(
        "app.features.projects.service.probe_web",
        lambda **kwargs: {"reachable": False, "credentials_present": True, "error": "down"},
    )
    with _client() as c:
        created = c.post(
            "/api/v1/projects",
            headers=_headers(),
            json={
                "name": "坏探测",
                "system_label": "X",
                "web_url": "https://example.com",
                "web_user": "u",
                "web_password": "p",
                "sql_host": "127.0.0.1",
                "sql_user": "ro",
                "sql_password": "ro",
                "skip_live_sql": True,
            },
        )
        body = created.json()
        assert body["code"] == "ARW_TARGET_UNREACHABLE"
        listed = c.get("/api/v1/projects").json()["data"]
        assert all(p["name"] != "坏探测" for p in listed)


def test_reconcile_writes_report(monkeypatch):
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
        pid = _create_fixture_project(c, "对账")
        assert c.post(f"/api/v1/projects/{pid}/discover", headers=_headers()).json()["code"] == "ARW_OK"
        r = c.post(f"/api/v1/projects/{pid}/catalog/reconcile", headers=_headers())
        assert r.json()["code"] == "ARW_OK"
        assert "functions" in r.json()["data"]

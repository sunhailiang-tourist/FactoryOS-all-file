"""
切片 DoD 回归（对齐新阶段机：业务动作推进）。
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from adapters.db_readonly import ReadOnlyViolation, assert_write_forbidden
from app.features.capabilities import service as caps_service
from app.features.pipeline import service as pipe
from app.main import app
from app.platform.workspace import pool_dir

HDR = {"X-Actor-Id": "actor_it"}
HDR_BIZ = {"X-Actor-Id": "actor_biz"}
HDR_ADMIN = {"X-Actor-Id": "actor_admin"}


def _until(days=30) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def _mock_probe(monkeypatch):
    # targets.service 已 from-import probe_readonly，须补丁服务内绑定名
    monkeypatch.setattr(
        "app.features.targets.service.probe_readonly",
        lambda cfg=None: {"reachable": True, "latency_ms": 1},
    )


def test_m3_readonly_guard_rejects_write():
    with pytest.raises(ReadOnlyViolation):
        assert_write_forbidden("UPDATE t SET x=1")
    with pytest.raises(ReadOnlyViolation):
        assert_write_forbidden("DELETE FROM t")


def test_s1_authz_missing_on_target():
    with TestClient(app) as c:
        r = c.post(
            "/api/v1/targets",
            headers=HDR,
            json={
                "env": "sandbox",
                "dsn_ref": "env:default",
                "authorization_id": "no-such",
                "label": "t",
            },
        )
        assert r.json()["code"] == "ARW_AUTHZ_MISSING"


def test_s1_authz_target_work_item_and_probe(monkeypatch):
    _mock_probe(monkeypatch)
    with TestClient(app) as c:
        a = c.post(
            "/api/v1/authorizations",
            headers=HDR,
            json={"type": "written_ro", "evidence_url": "file://auth.pdf", "valid_until": _until()},
        )
        aid = a.json()["data"]["id"]
        t = c.post(
            "/api/v1/targets",
            headers=HDR,
            json={"env": "sandbox", "dsn_ref": "env:default", "authorization_id": aid, "label": "ais"},
        )
        tid = t.json()["data"]["id"]
        w = c.post("/api/v1/work-items", headers=HDR, json={"target_id": tid})
        assert w.json()["code"] == "ARW_OK"
        assert int(w.json()["data"]["pipeline_stage"]) == 1
        p = c.post(f"/api/v1/targets/{tid}/probe", headers=HDR)
        assert p.json()["code"] == "ARW_OK"
        assert int(pipe.get_work_item(w.json()["data"]["id"])["pipeline_stage"]) == 2


def test_s3_capability_schema_and_f2():
    with TestClient(app) as c:
        tmpl = c.get("/api/v1/capabilities/templates/sales_lookup_deal_price")
        doc = tmpl.json()["data"]
        bad = dict(doc)
        del bad["eval_suite_ref"]
        assert c.post("/api/v1/capabilities", headers=HDR_BIZ, json=bad).json()["code"] == "ARW_VALIDATION_ERROR"

        f2 = dict(doc)
        f2["fidelity"] = "F2"
        f2["capability_id"] = "sales.lookup_deal_price_f2"
        assert (
            c.post("/api/v1/capabilities", headers=HDR_BIZ, json=f2).json()["code"]
            == "ARW_FIDELITY_MISMATCH"
        )
        f2["rule_sources"] = [{"kind": "document", "ref": "sop.md"}]
        assert c.post("/api/v1/capabilities", headers=HDR_BIZ, json=f2).json()["code"] == "ARW_OK"


def test_s4_gate_blocked_and_sod(monkeypatch):
    _mock_probe(monkeypatch)
    with TestClient(app) as c:
        c.patch("/api/v1/settings/sod", headers=HDR_ADMIN, json={"enabled": True})
        a = c.post(
            "/api/v1/authorizations",
            headers=HDR,
            json={"type": "ro", "evidence_url": "u", "valid_until": _until()},
        )
        aid = a.json()["data"]["id"]
        t = c.post(
            "/api/v1/targets",
            headers=HDR,
            json={"env": "sandbox", "dsn_ref": "x", "authorization_id": aid, "label": "t"},
        )
        tid = t.json()["data"]["id"]
        doc = caps_service.get_template("sales_lookup_deal_price")
        doc["capability_id"] = "sales.lookup_deal_price_sod"
        caps_service.create_capability(doc, "actor_biz")
        w = c.post(
            "/api/v1/work-items",
            headers=HDR,
            json={"target_id": tid, "capability_id": doc["capability_id"]},
        )
        wid = w.json()["data"]["id"]
        c.post(f"/api/v1/targets/{tid}/probe", headers=HDR)
        c.post(
            "/api/v1/evidence/jobs",
            headers=HDR,
            json={"target_id": tid, "adapter": "rea", "work_item_id": wid},
        )
        assert int(pipe.get_work_item(wid)["pipeline_stage"]) == 3
        c.patch(
            f"/api/v1/capabilities/{doc['capability_id']}",
            headers=HDR_BIZ,
            json={"status": "in_review"},
        )
        assert int(pipe.get_work_item(wid)["pipeline_stage"]) == 4

        assert (
            c.post(
                "/api/v1/coding/jobs",
                headers=HDR,
                json={"work_item_id": wid, "agent_id": "cursor"},
            ).json()["code"]
            == "ARW_GATE_BLOCKED"
        )

        assert (
            c.post(
                "/api/v1/gates/capability_review/decide",
                headers=HDR_BIZ,
                json={
                    "work_item_id": wid,
                    "decision": "approve",
                    "comment": "ok",
                    "seen_evidence_ids": ["e1"],
                    "seen_risk_class": "R0_read",
                },
            ).json()["code"]
            == "ARW_OK"
        )
        assert int(pipe.get_work_item(wid)["pipeline_stage"]) == 5
        assert (
            c.post(
                "/api/v1/coding/jobs",
                headers=HDR_BIZ,
                json={"work_item_id": wid, "agent_id": "cursor"},
            ).json()["code"]
            == "ARW_SOD_VIOLATION"
        )
        enc3 = c.post(
            "/api/v1/coding/jobs",
            headers=HDR,
            json={"work_item_id": wid, "agent_id": "cursor"},
        )
        assert enc3.json()["code"] == "ARW_ACCEPTED"
        job_id = enc3.json()["data"]["id"]
        p = pool_dir(doc["capability_id"], doc["version"])
        assert (p / "agent_plan.md").is_file()
        done = c.post(
            f"/api/v1/jobs/{job_id}/agent-complete",
            headers=HDR,
            json={"test_exit_code": 0},
        )
        assert done.json()["code"] == "ARW_OK"
        assert (
            c.post(
                f"/api/v1/jobs/{job_id}/agent-complete",
                headers=HDR,
                json={"test_exit_code": 0},
            ).json()["code"]
            == "ARW_CONFLICT"
        )


def test_s2_evidence_adapters(monkeypatch):
    _mock_probe(monkeypatch)
    with TestClient(app) as c:
        a = c.post(
            "/api/v1/authorizations",
            headers=HDR,
            json={"type": "ro", "evidence_url": "u", "valid_until": _until()},
        )
        aid = a.json()["data"]["id"]
        t = c.post(
            "/api/v1/targets",
            headers=HDR,
            json={"env": "sandbox", "dsn_ref": "x", "authorization_id": aid, "label": "t"},
        )
        tid = t.json()["data"]["id"]
        w = c.post("/api/v1/work-items", headers=HDR, json={"target_id": tid})
        wid = w.json()["data"]["id"]
        c.post(f"/api/v1/targets/{tid}/probe", headers=HDR)
        rea = c.post(
            "/api/v1/evidence/jobs",
            headers=HDR,
            json={"target_id": tid, "adapter": "rea", "work_item_id": wid},
        )
        assert rea.json()["code"] in {"ARW_ACCEPTED", "ARW_UPSTREAM_TIMEOUT"}
        if rea.json()["code"] == "ARW_ACCEPTED":
            assert rea.json()["data"]["summary"].get("bytes", 0) > 0
        sc = c.post(
            "/api/v1/evidence/jobs",
            headers=HDR,
            json={"target_id": tid, "adapter": "schemacrawler", "work_item_id": wid},
        )
        assert sc.json()["code"] in {"ARW_ACCEPTED", "ARW_UPSTREAM_TIMEOUT"}


def test_s7_audit_desensitize_required():
    with TestClient(app) as c:
        r = c.post(
            "/api/v1/audit/export",
            headers=HDR,
            json={"work_item_id": "x", "desensitize": False},
        )
        assert r.json()["code"] == "ARW_DESENSITIZE_REQUIRED"

"""
全量回归：GWT#1–10 + SMART M1–M6 + 垂直业务链（阶段由业务动作推进）。

绝对要求：代码级、可断言；主路径禁止手推 stage。
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jsonschema
import pytest
from fastapi.testclient import TestClient

from adapters.db_readonly import ReadOnlyViolation, assert_readonly_sql, assert_write_forbidden
from adapters.rea import collect_behavior
from adapters.schemacrawler import collect_structure, resolve_schemacrawler_bin, run_cli_version
from app.features.pipeline import service as pipe
from app.main import app
from app.platform.errors import ArwError
from app.platform.workspace import pool_dir

ROOT = Path(__file__).resolve().parents[3]
GOLD = ROOT / "05-证据与试金石" / "验收样例" / "05_order_price_gold.json"
SCHEMA = ROOT / "03-机读契约" / "能力元模型.schema.json"
WEB_REG = ROOT / "07-工程实现" / "前端-web" / "src" / "platform" / "registry.ts"
WEB_MAIN = ROOT / "07-工程实现" / "前端-web" / "src" / "main.tsx"
STATUS_YAML = ROOT / "03-机读契约" / "状态码.yaml"
STATUS_TS = ROOT / "07-工程实现" / "前端-web" / "src" / "generated" / "statusCodes.ts"

IT = {"X-Actor-Id": "actor_it"}
BIZ = {"X-Actor-Id": "actor_biz"}
ADMIN = {"X-Actor-Id": "actor_admin"}
AUDIT = {"X-Actor-Id": "actor_audit"}


def _until(days: int = 60) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def _write_gold_lookup(capability_id: str, version: str, *, corrupt: bool = False) -> Path:
    rows = json.loads(GOLD.read_text(encoding="utf-8"))[:10]
    index: dict = {}
    for r in rows:
        key = f"{r['CUSTOMER_NUMBER']}::{r['MATERIAL_NUMBER']}"
        if key in index:
            continue
        index[key] = {
            "ftaxprice": 0.0 if corrupt else float(r["FTAXPRICE"]),
            "fprice": float(r["FPRICE"]),
            "fbillno": r["FBILLNO"],
            "fdate": r["FDATE"],
        }
    code_dir = pool_dir(capability_id, version) / "code"
    code_dir.mkdir(parents=True, exist_ok=True)
    path = code_dir / "lookup.py"
    path.write_text(
        "INDEX = "
        + json.dumps(index, ensure_ascii=False)
        + """

def lookup(inp):
    c = (inp or {}).get("customer_number") or ""
    m = (inp or {}).get("material_number") or ""
    if not c or not m or c == "__none__":
        return {"empty": True}
    hit = INDEX.get(f"{c}::{m}")
    if not hit:
        return {"empty": True}
    return dict(hit)
""",
        encoding="utf-8",
    )
    return path


def _mock_probe_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    """单元环境不依赖外网库；探测成功以驱动 stage 1→2。"""
    monkeypatch.setattr(
        "app.features.targets.service.probe_readonly",
        lambda cfg=None: {"reachable": True, "latency_ms": 1},
    )


def test_gwt1_capability_schema_contract():
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    tmpl = json.loads(
        (
            ROOT
            / "07-工程实现/后端-api/app/features/capabilities/domain_templates/sales_lookup_deal_price.json"
        ).read_text(encoding="utf-8")
    )
    jsonschema.validate(instance=tmpl, schema=schema)
    bad = dict(tmpl)
    del bad["eval_suite_ref"]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=bad, schema=schema)


def test_gwt2_health_and_m4_status_codes_同源():
    with TestClient(app) as c:
        r = c.get("/health")
        assert r.json()["code"] == "ARW_OK"
        api_codes = [x["code"] for x in c.get("/api/v1/meta/status-codes").json()["data"]["codes"]]
    import yaml

    yaml_codes = [x["code"] for x in yaml.safe_load(STATUS_YAML.read_text(encoding="utf-8"))["codes"]]
    assert api_codes == yaml_codes
    ts = STATUS_TS.read_text(encoding="utf-8")
    for code in yaml_codes:
        assert code in ts


def test_gwt3_s8_frontend_registry_13_and_it_targets_menu():
    """
    IA 条数与 main.tsx EXPECTED_MODULES 对齐现网（含先验资料台/仓库等 → 22）。
    """
    text = WEB_REG.read_text(encoding="utf-8")
    prefixes = re.findall(r'routePrefix:\s*"([^"]+)"', text)
    assert len(prefixes) == 22  # 与 registry 真源 / test_frontend_registry_parse 一致
    assert 'menuLabel: "项目"' in text
    # 产品 V1：侧栏主路径含项目；旧「目标系统」保留路由但不进菜单
    assert re.search(r'id:\s*"projects"[\s\S]*?inMenu:\s*true', text)
    assert re.search(r'id:\s*"targets"[\s\S]*?inMenu:\s*false', text)
    assert re.search(r'id:\s*"project-prior"', text)
    main = WEB_MAIN.read_text(encoding="utf-8")
    assert "EXPECTED_MODULES = 22" in main
    assert "m.inMenu" in (WEB_REG.parent.parent / "App.tsx").read_text(encoding="utf-8")


def test_smart_m3_readonly_violation_on_write_sql():
    with pytest.raises(ReadOnlyViolation):
        assert_write_forbidden("UPDATE dbo.T SET a=1")
    with pytest.raises(ReadOnlyViolation):
        assert_write_forbidden("DELETE FROM dbo.T")
    assert_readonly_sql("SELECT 1 AS ok")


def test_gwt5_rea_no_har_explicit_fail(monkeypatch, tmp_path):
    """
    无 HAR 且无 rea CLI → 显式 ARW_UPSTREAM_TIMEOUT（禁静默成功）。
    历史债：曾 patch adapters.rea.shutil.which，但 shutil 不在该模块命名空间
    （which 在 local_config）；改为直接 stub resolve_rea_bin。
    """
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    from app.platform import sqlite_meta
    from app.platform.actors import seed_actors

    sqlite_meta.init_schema()
    seed_actors()
    import adapters.rea as rea_mod

    monkeypatch.setattr(rea_mod, "_find_har", lambda explicit=None: None)
    monkeypatch.setattr(rea_mod, "resolve_rea_bin", lambda: None)
    with pytest.raises(ArwError) as ei:
        collect_behavior("ev-no-har")
    assert ei.value.code == "ARW_UPSTREAM_TIMEOUT"


def test_p1_schemacrawler_cli_path(monkeypatch, tmp_path):
    """CLI 路径常绿：注入假 binary，必须 engine=cli 且 bytes>0。"""
    import os

    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    from app.platform import sqlite_meta

    sqlite_meta.init_schema()
    sc_name = tmp_path / "schemacrawler"
    sc_name.write_text("#!/bin/sh\necho SchemaCrawler 16.fake\n", encoding="utf-8")
    sc_name.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path) + os.pathsep + os.environ.get("PATH", ""))

    assert resolve_schemacrawler_bin()
    out = run_cli_version(str(sc_name))
    assert "SchemaCrawler" in out or "16" in out
    summary = collect_structure("ev-cli")
    assert summary["engine"] == "cli"
    assert summary["bytes"] > 0


def test_vertical_business_chain_full_gwt_smart(monkeypatch):
    """业务动作推进阶段：创建WI→probe→证据→提交审核→Gate→编码→Verify→Publish→审计。"""
    assert GOLD.is_file()
    _mock_probe_ok(monkeypatch)

    with TestClient(app) as c:
        a = c.post(
            "/api/v1/authorizations",
            headers=IT,
            json={"type": "written_ro", "evidence_url": "file://reg-auth", "valid_until": _until()},
        )
        assert a.json()["code"] == "ARW_OK"
        aid = a.json()["data"]["id"]

        assert (
            c.post(
                "/api/v1/targets",
                headers=IT,
                json={"env": "sandbox", "dsn_ref": "env:default", "authorization_id": "missing", "label": "x"},
            ).json()["code"]
            == "ARW_AUTHZ_MISSING"
        )

        t = c.post(
            "/api/v1/targets",
            headers=IT,
            json={"env": "sandbox", "dsn_ref": "env:default", "authorization_id": aid, "label": "AIS-reg"},
        )
        tid = t.json()["data"]["id"]

        tmpl = c.get("/api/v1/capabilities/templates/sales_lookup_deal_price").json()["data"]
        doc = dict(tmpl)
        doc["capability_id"] = f"sales.lookup_deal_price_reg_{datetime.now().strftime('%H%M%S%f')}"
        assert c.post("/api/v1/capabilities", headers=BIZ, json=doc).json()["code"] == "ARW_OK"
        cid, ver = doc["capability_id"], doc["version"]

        w = c.post(
            "/api/v1/work-items",
            headers=IT,
            json={"target_id": tid, "capability_id": cid},
        )
        assert w.json()["code"] == "ARW_OK"
        wid = w.json()["data"]["id"]
        assert int(w.json()["data"]["pipeline_stage"]) == 1  # 授权绑定

        # 未 Gate 编码
        assert (
            c.post(
                "/api/v1/coding/jobs",
                headers=IT,
                json={"work_item_id": wid, "agent_id": "cursor"},
            ).json()["code"]
            == "ARW_GATE_BLOCKED"
        )

        probe = c.post(f"/api/v1/targets/{tid}/probe", headers=IT)
        assert probe.json()["code"] == "ARW_OK"
        assert probe.json()["data"]["reachable"] is True
        assert int(pipe.get_work_item(wid)["pipeline_stage"]) == 2

        rea = c.post(
            "/api/v1/evidence/jobs",
            headers=IT,
            json={"target_id": tid, "adapter": "rea", "work_item_id": wid},
        )
        assert rea.json()["code"] == "ARW_ACCEPTED", rea.json()
        assert int(rea.json()["data"]["summary"].get("bytes") or 0) > 0
        assert int(pipe.get_work_item(wid)["pipeline_stage"]) == 3

        # 结构证据（CLI 或 IS）；不可达须显式码
        sc = c.post(
            "/api/v1/evidence/jobs",
            headers=IT,
            json={"target_id": tid, "adapter": "schemacrawler", "work_item_id": wid},
        )
        assert sc.json()["code"] in {"ARW_ACCEPTED", "ARW_UPSTREAM_TIMEOUT"}

        # 提交审核 → stage 4
        sub = c.patch(
            f"/api/v1/capabilities/{cid}",
            headers=BIZ,
            json={"status": "in_review"},
        )
        assert sub.json()["code"] == "ARW_OK", sub.json()
        assert int(pipe.get_work_item(wid)["pipeline_stage"]) == 4

        c.patch("/api/v1/settings/sod", headers=ADMIN, json={"enabled": True})
        g = c.post(
            "/api/v1/gates/capability_review/decide",
            headers=BIZ,
            json={
                "work_item_id": wid,
                "decision": "approve",
                "comment": "业务确认",
                "seen_evidence_ids": ["e1"],
                "seen_risk_class": "R0_read",
            },
        )
        assert g.json()["code"] == "ARW_OK", g.json()
        assert int(pipe.get_work_item(wid)["pipeline_stage"]) == 5

        assert (
            c.post(
                "/api/v1/coding/jobs",
                headers=BIZ,
                json={"work_item_id": wid, "agent_id": "cursor"},
            ).json()["code"]
            == "ARW_SOD_VIOLATION"
        )

        enc = c.post(
            "/api/v1/coding/jobs",
            headers=IT,
            json={"work_item_id": wid, "agent_id": "cursor"},
        )
        assert enc.json()["code"] == "ARW_ACCEPTED"
        job_id = enc.json()["data"]["id"]
        root = pool_dir(cid, ver)
        assert (root / "agent_plan.md").is_file()
        assert (root / "agent_job.json").is_file()
        assert (root / "IMPLEMENT.md").is_file()

        _write_gold_lookup(cid, ver)
        assert (
            c.post(
                f"/api/v1/jobs/{job_id}/agent-complete",
                headers=IT,
                json={"test_exit_code": 0},
            ).json()["code"]
            == "ARW_OK"
        )
        assert (
            c.post(
                f"/api/v1/jobs/{job_id}/agent-complete",
                headers=IT,
                json={"test_exit_code": 0},
            ).json()["code"]
            == "ARW_CONFLICT"
        )
        assert int(pipe.get_work_item(wid)["pipeline_stage"]) == 6

        v_ok = c.post(
            "/api/v1/verify/runs",
            headers=BIZ,
            json={"work_item_id": wid, "suite_id": "sales.lookup_deal_price"},
        )
        assert v_ok.json()["code"] == "ARW_ACCEPTED", v_ok.json()
        report = v_ok.json()["data"]["report"]
        assert report["golden_pass"] >= 3
        assert report["negative_pass"] >= 2
        assert report["boundary_pass"] >= 2
        assert report["lookup_p95_ms"] < 8000
        assert int(pipe.get_work_item(wid)["pipeline_stage"]) == 7

        import sys

        _write_gold_lookup(cid, ver, corrupt=True)
        sys.modules.pop("arw_lookup", None)
        assert (
            c.post(
                "/api/v1/verify/runs",
                headers=BIZ,
                json={"work_item_id": wid, "suite_id": "sales.lookup_deal_price"},
            ).json()["code"]
            == "ARW_VERIFY_FAILED"
        )
        _write_gold_lookup(cid, ver, corrupt=False)
        sys.modules.pop("arw_lookup", None)

        pub = c.post(
            "/api/v1/publish",
            headers=AUDIT,
            json={"work_item_id": wid, "version": ver},
        )
        assert pub.json()["code"] == "ARW_OK", pub.json()
        assert (pool_dir(cid, ver) / "mcp_tool.json").is_file()
        assert int(pipe.get_work_item(wid)["pipeline_stage"]) == 8
        assert (
            c.post(
                "/api/v1/publish",
                headers=AUDIT,
                json={"work_item_id": wid, "version": ver},
            ).json()["code"]
            == "ARW_PUBLISH_FROZEN"
        )

        assert (
            c.post(
                "/api/v1/audit/export",
                headers=AUDIT,
                json={"work_item_id": wid, "desensitize": False},
            ).json()["code"]
            == "ARW_DESENSITIZE_REQUIRED"
        )
        des = c.post(
            "/api/v1/audit/export",
            headers=AUDIT,
            json={"work_item_id": wid, "desensitize": True},
        )
        assert des.json()["code"] == "ARW_OK"
        assert des.json()["data"]["sha256"]
        assert Path(des.json()["data"]["package_ref"]).is_file()

        c.patch("/api/v1/settings/sod", headers=ADMIN, json={"enabled": False})


def test_import_boundary_adapters_no_fastapi():
    adapters_root = ROOT / "07-工程实现" / "后端-api" / "adapters"
    offenders = []
    for py in adapters_root.rglob("*.py"):
        txt = py.read_text(encoding="utf-8")
        if re.search(r"^\s*(import|from)\s+fastapi", txt, re.M):
            offenders.append(str(py))
    assert not offenders

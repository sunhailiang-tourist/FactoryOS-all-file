"""
S0 验收：health · 状态码同源 · actors 种子。
"""

from __future__ import annotations

from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from app.main import app
from app.platform.status_codes import list_codes


def test_health_arw_ok():
    with TestClient(app) as client:
        r = client.get("/health")
        assert r.status_code == 200
        body = r.json()
        assert body["code"] == "ARW_OK"
        assert body["data"]["status"] == "up"
        assert "request_id" in body


def test_status_codes_match_yaml():
    contract = (
        Path(__file__).resolve().parents[3] / "03-机读契约" / "状态码.yaml"
    )
    with contract.open(encoding="utf-8") as f:
        doc = yaml.safe_load(f)
    yaml_codes = [c["code"] for c in doc["codes"]]
    api_codes = [c["code"] for c in list_codes()]
    assert api_codes == yaml_codes

    with TestClient(app) as client:
        r = client.get("/api/v1/meta/status-codes")
        assert r.json()["code"] == "ARW_OK"
        assert [c["code"] for c in r.json()["data"]["codes"]] == yaml_codes


def test_actors_seeded():
    with TestClient(app) as client:
        r = client.get("/api/v1/meta/actors")
        assert r.json()["code"] == "ARW_OK"
        ids = {a["actor_id"] for a in r.json()["data"]["actors"]}
        assert {"actor_biz", "actor_it", "actor_audit", "actor_admin"} <= ids

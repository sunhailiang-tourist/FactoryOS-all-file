# -*- coding: utf-8 -*-
"""连接配置 parse / needs_auth / 上传单测。"""
from __future__ import annotations

from pathlib import Path


def test_parse_env_and_needs_auth():
    from app.features.projects.prior_connect import needs_connect_auth, parse_env_text

    env = parse_env_text(
        "# comment\n"
        "BASE_URL=http://10.1.2.3:8090/app\n"
        "PASSWORD=secret\n"
        "export USERNAME=u1\n"
    )
    assert env["BASE_URL"].startswith("http://10.")
    assert env["USERNAME"] == "u1"
    assert needs_connect_auth("http://10.1.2.3:8090/app/a", env) is True
    assert needs_connect_auth("https://openapi.example.com/ApiDoc", env) is False
    assert needs_connect_auth("http://192.168.1.9/x", {}) is True


def test_upload_connect_env(tmp_path, monkeypatch):
    from app.features.projects import prior_connect
    from app.platform import workspace as ws

    monkeypatch.setattr(ws, "workspace_root", lambda: tmp_path)
    monkeypatch.setattr(
        prior_connect,
        "resolve_system_label",
        lambda _pid: "演示系统",
    )
    text = (
        "BASE_URL=http://10.0.0.8:8090/app\n"
        "ACCT_ID=acct\n"
        "USERNAME=demo\n"
        "PASSWORD=x\n"
    ).encode("utf-8")
    st = prior_connect.upload_connect_env(
        "proj",
        content=text,
        actor_id="actor_it",
        filename="connect.env",
    )
    assert st["ok"] is True
    assert st["present"] is True
    assert st["base_url"].startswith("http://10.0.0.8")
    assert "PASSWORD" not in str(st.get("base_url"))
    path = (
        tmp_path
        / "项目组"
        / "演示系统"
        / "连接配置"
        / "connect.env"
    )
    assert path.is_file()
    assert "PASSWORD=x" in path.read_text(encoding="utf-8")


def test_upload_accepts_vendor_alias(tmp_path, monkeypatch):
    from app.features.projects import prior_connect
    from app.platform import workspace as ws

    monkeypatch.setattr(ws, "workspace_root", lambda: tmp_path)
    monkeypatch.setattr(
        prior_connect,
        "resolve_system_label",
        lambda _pid: "金蝶云星空",
    )
    text = b"KINGDEE_BASE_URL=http://10.0.0.9:8090/k3cloud\n"
    st = prior_connect.upload_connect_env(
        "proj", content=text, actor_id="a", filename=".env"
    )
    assert st["ok"] is True
    assert st["base_url"].startswith("http://10.0.0.9")

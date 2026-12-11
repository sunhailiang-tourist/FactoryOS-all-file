# -*- coding: utf-8 -*-
"""通用连接鉴权抓取单测（无厂商专用断言）。"""
from __future__ import annotations

from unittest.mock import MagicMock, patch


def test_login_paths_from_env():
    from app.features.projects.connect_auth_fetch import _login_paths

    assert _login_paths({"LOGIN_PATHS": "a.svc, b.svc"}) == ["a.svc", "b.svc"]
    assert _login_paths({"LOGIN_URL": "https://x/login"}) == ["https://x/login"]


def test_site_root_expands_doc_candidates():
    from app.features.projects.connect_auth_fetch import fetch_authenticated_markdown

    env = {
        "BASE_URL": "http://example.test/app",
        "LOGIN_PATHS": "auth/login",
        "USERNAME": "u",
        "PASSWORD": "p",
        "ACCT_ID": "a1",
    }

    login_resp = MagicMock()
    login_resp.read.return_value = b'{"success": true}'
    login_resp.headers = {"Content-Type": "application/json"}
    login_resp.__enter__.return_value = login_resp
    login_resp.__exit__.return_value = False

    root_resp = MagicMock()
    root_resp.read.return_value = b"<html><body>portal</body></html>"
    root_resp.geturl.return_value = "http://example.test/app"
    root_resp.headers = {"Content-Type": "text/html"}
    root_resp.__enter__.return_value = root_resp
    root_resp.__exit__.return_value = False

    swagger_body = (
        b'{"openapi":"3.0.0","info":{"title":"Demo API","version":"1"},'
        b'"paths":{"/ping":{"get":{"summary":"ping"}}}}'
    )
    swagger_resp = MagicMock()
    swagger_resp.read.return_value = swagger_body
    swagger_resp.geturl.return_value = "http://example.test/app/openapi.json"
    swagger_resp.headers = {"Content-Type": "application/json"}
    swagger_resp.__enter__.return_value = swagger_resp
    swagger_resp.__exit__.return_value = False

    def open_side_effect(req, timeout=None):  # noqa: ARG001
        url = req.full_url if hasattr(req, "full_url") else str(req.get_full_url())
        if "auth/login" in url:
            return login_resp
        if url.rstrip("/").endswith("openapi.json") or "/openapi.json" in url:
            return swagger_resp
        if url.rstrip("/").endswith("/app") or url.endswith("/app/"):
            return root_resp
        # 其它文档候选 404
        raise OSError("skip")

    opener = MagicMock()
    opener.open.side_effect = open_side_effect

    with patch(
        "app.features.projects.connect_auth_fetch.build_opener",
        return_value=opener,
    ):
        out = fetch_authenticated_markdown(
            "http://example.test/app",
            env=env,
            timeout_sec=5.0,
        )
    assert out["ok"] is True
    assert out["engine"] == "connect_auth"
    assert "Demo API" in out["markdown"] or "openapi" in out["markdown"].lower()
    assert "连接探活" not in out["markdown"]
    assert "金蝶" not in out["markdown"]

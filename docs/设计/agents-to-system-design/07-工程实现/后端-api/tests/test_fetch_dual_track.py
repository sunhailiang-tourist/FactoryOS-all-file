# -*- coding: utf-8 -*-
"""双轨通用性 · B1/B2/B9 及 LOGIN_BODY 兼容单测。"""
from __future__ import annotations

from app.features.projects.prior_connect import needs_connect_auth, parse_env_text
from app.features.projects.connect_auth_fetch import _login_bodies, _auth_mode
from app.features.projects.prior_library import _webapi_catalog_from_text


def test_b1_public_urls_no_auth():
    assert needs_connect_auth("https://github.com/a/b", {}) is False
    assert needs_connect_auth("https://openapi.example.com/ApiDoc", {}) is False


def test_b2_private_ip_needs_env():
    assert needs_connect_auth("http://10.1.2.3:8090/app", {}) is True
    assert needs_connect_auth("http://192.168.1.9/x", {}) is True


def test_b9_public_ip_without_env_is_public_track():
    """公网 IP 无 env → 不鉴权（不得误报需 connect_env）。"""
    assert needs_connect_auth("http://58.210.201.106:8090/k3cloud", {}) is False
    assert (
        needs_connect_auth(
            "http://58.210.201.106:8090/k3cloud",
            {"BASE_URL": "http://58.210.201.106:8090/k3cloud"},
        )
        is True
    )


def test_login_body_template():
    env = parse_env_text(
        "USERNAME=u1\nPASSWORD=p1\nACCT_ID=a1\n"
        'LOGIN_BODY={"user":"${USERNAME}","pass":"${PASSWORD}","acct":"${ACCT_ID}"}\n'
    )
    bodies = _login_bodies(env)
    assert len(bodies) == 1
    assert bodies[0]["user"] == "u1"
    assert bodies[0]["pass"] == "p1"
    assert bodies[0]["acct"] == "a1"


def test_default_login_body_without_template():
    env = {
        "ACCT_ID": "a",
        "USERNAME": "u",
        "APP_ID": "id",
        "APP_SECRET": "sec",
        "LCID": "2052",
    }
    bodies = _login_bodies(env)
    assert bodies[0]["appId"] == "id"
    assert bodies[0]["acctID"] == "a"


def test_auth_mode_auto():
    assert _auth_mode({}) == "auto"
    assert _auth_mode({"AUTH_MODE": "bearer"}) == "bearer"


def test_catalog_from_openapi_json_text():
    text = (
        '{"openapi":"3.0.0","paths":{"/ping":{"get":'
        '{"summary":"探活","responses":{"200":{"description":"ok"}}}}}}'
    )
    cat = _webapi_catalog_from_text(text, source="http://x/openapi.json")
    assert cat is not None
    assert cat["api_count"] >= 1
    assert cat["apis"][0]["summary"] == "探活"

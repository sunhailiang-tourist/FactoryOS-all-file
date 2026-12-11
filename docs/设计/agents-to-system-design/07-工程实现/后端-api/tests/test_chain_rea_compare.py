"""单链 HAR 与黄金对照。成交价录包字段不一致时不得写成执行策略。"""

from __future__ import annotations

import json
from pathlib import Path

from adapters.rea import confirm_har_with_rea, observe_har_calls
from app.features.projects.reverse_jobs import _compare_chain

_ROOT = Path(__file__).resolve().parents[3] / "05-证据与试金石" / "REA主粮"
_GOLD = json.loads((_ROOT / "captures" / "成交价-黄金三联对照.json").read_text(encoding="utf-8"))


def test_sale_order_list_har_fields_do_not_match_gold():
    observed = observe_har_calls(_ROOT / "har" / "成交价回查-销售订单列表.har")
    result = _compare_chain(observed, _GOLD, ["SAL_QueryLatestPrice"])
    assert result["ok"] is False
    assert result["reason"] == "field_keys_mismatch"
    assert "SAL_SaleOrder" in result["observed_form_ids"]
    assert result["endpoint_ok"] is True


def test_latest_price_har_does_not_pass():
    observed = observe_har_calls(_ROOT / "har" / "成交价回查.har")
    result = _compare_chain(observed, _GOLD, ["SAL_QueryLatestPrice"])
    assert result["ok"] is False
    assert result["reason"] in {"banned_form_id", "form_id_mismatch"}


def test_matching_field_keys_pass_compare():
    observed = {
        "form_ids": [_GOLD["formId"]],
        "endpoints": [f"http://example{_GOLD['endpoint']}"],
        "field_keys": [_GOLD["fieldKeys"]],
    }
    result = _compare_chain(observed, _GOLD, list(_GOLD.get("banned") or ["SAL_QueryLatestPrice"]))
    assert result["ok"] is True
    assert result["reason"] == ""
    assert result["expect_endpoint"] == _GOLD["endpoint"]


def test_endpoint_comes_from_gold_not_code():
    gold = dict(_GOLD)
    gold["endpoint"] = "/any/DynamicFormService.Call.common.kdsvc"
    observed = {
        "form_ids": [gold["formId"]],
        "endpoints": [f"http://host{gold['endpoint']}"],
        "field_keys": [gold["fieldKeys"]],
    }
    result = _compare_chain(observed, gold, ["SAL_QueryLatestPrice"])
    assert result["ok"] is True
    assert result["expect_endpoint"] == gold["endpoint"]


def test_gold_without_endpoint_stops():
    gold = dict(_GOLD)
    gold["endpoint"] = ""
    observed = {
        "form_ids": [gold["formId"]],
        "endpoints": ["http://host/anything"],
        "field_keys": [gold["fieldKeys"]],
    }
    result = _compare_chain(observed, gold, [])
    assert result["ok"] is False
    assert result["reason"] == "endpoint_missing_in_gold"


def test_rea_missing_is_not_confirmation(monkeypatch):
    import adapters.rea as rea_mod

    monkeypatch.setattr(rea_mod, "resolve_rea_bin", lambda _cfg=None: None)
    result = confirm_har_with_rea(
        _ROOT / "har" / "成交价回查-销售订单列表.har",
        form_id=str(_GOLD["formId"]),
        endpoint_marker=str(_GOLD["endpoint"]),
    )
    assert result["confirmed"] is False
    assert result["reason"] == "rea_cli_absent"


def test_confirm_normalizes_incomplete_har_then_passes(tmp_path, monkeypatch):
    """缺 startedDateTime 的录包须先补 schema，再交给 rea；假 CLI 校验规范化后的路径可读。"""
    import adapters.rea as rea_mod
    import subprocess

    incomplete = {
        "log": {
            "version": "1.2",
            "creator": {"name": "t", "version": "1"},
            "entries": [
                {
                    "request": {
                        "method": "POST",
                        "url": f"http://h{_GOLD['endpoint']}",
                        "headers": [],
                        "queryString": [],
                        "cookies": [],
                        "headersSize": -1,
                        "bodySize": 20,
                        "postData": {
                            "mimeType": "application/json",
                            "text": json.dumps(
                                {"FormId": _GOLD["formId"], "FieldKeys": "FNumber"},
                                ensure_ascii=False,
                            ),
                        },
                    },
                    "response": {
                        "status": 200,
                        "statusText": "OK",
                        "httpVersion": "HTTP/1.1",
                        "headers": [],
                        "cookies": [],
                        "content": {"size": 0, "mimeType": "application/json"},
                        "redirectURL": "",
                        "headersSize": -1,
                        "bodySize": -1,
                    },
                    "cache": {},
                    "timings": {"send": 0, "wait": 0, "receive": 0},
                }
            ],
        }
    }
    har = tmp_path / "incomplete.har"
    har.write_text(json.dumps(incomplete, ensure_ascii=False), encoding="utf-8")

    fake_bin = tmp_path / "rea"
    fake_bin.write_text("#!/bin/sh\ncat >/dev/null\n", encoding="utf-8")
    fake_bin.chmod(0o755)

    def _fake_run(cmd, **_kwargs):
        path = Path(cmd[2])
        payload = path.read_text(encoding="utf-8")
        assert '"startedDateTime"' in payload
        assert '"httpVersion"' in payload
        out = (
            '{"ok":true,"formId":"'
            + _GOLD["formId"]
            + '","endpoint":"'
            + _GOLD["endpoint"]
            + '"}'
        )
        return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")

    monkeypatch.setattr(rea_mod, "resolve_rea_bin", lambda _cfg=None: str(fake_bin))
    monkeypatch.setattr(rea_mod.subprocess, "run", _fake_run)
    result = confirm_har_with_rea(
        har,
        form_id=str(_GOLD["formId"]),
        endpoint_marker=str(_GOLD["endpoint"]),
    )
    assert result["confirmed"] is True
    ready = Path(result["har_ready"])
    assert ready.is_file()
    assert ready != har or '"startedDateTime"' in har.read_text(encoding="utf-8")


def _minimal_har_doc(*, endpoint: str) -> dict:
    return {
        "log": {
            "version": "1.2",
            "creator": {"name": "t", "version": "1"},
            "entries": [
                {
                    "startedDateTime": "2026-10-20T09:35:17.212Z",
                    "time": 0,
                    "request": {
                        "method": "POST",
                        "url": f"http://h{endpoint}",
                        "httpVersion": "HTTP/1.1",
                        "headers": [],
                        "queryString": [],
                        "cookies": [],
                        "headersSize": -1,
                        "bodySize": 0,
                    },
                    "response": {
                        "status": 200,
                        "statusText": "OK",
                        "httpVersion": "HTTP/1.1",
                        "headers": [],
                        "cookies": [],
                        "content": {"size": 0, "mimeType": ""},
                        "redirectURL": "",
                        "headersSize": -1,
                        "bodySize": -1,
                    },
                    "cache": {},
                    "timings": {"send": 0, "wait": 0, "receive": 0},
                }
            ],
        }
    }


def test_confirm_rejects_rea_error_envelope(tmp_path, monkeypatch):
    import adapters.rea as rea_mod
    import subprocess

    har = tmp_path / "x.har"
    har.write_text(
        json.dumps(_minimal_har_doc(endpoint=str(_GOLD["endpoint"])), ensure_ascii=False),
        encoding="utf-8",
    )

    def _fake_run(cmd, **_kwargs):
        # 错误信封里故意带上 FormId 字符串，也不得算确认
        out = json.dumps(
            {
                "code": "invalid_request",
                "category": "invalid_input",
                "message": f"bad {_GOLD['formId']} {_GOLD['endpoint']}",
            },
            ensure_ascii=False,
        )
        return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")

    monkeypatch.setattr(rea_mod, "resolve_rea_bin", lambda _cfg=None: "/bin/echo")
    monkeypatch.setattr(rea_mod.subprocess, "run", _fake_run)
    result = confirm_har_with_rea(
        har,
        form_id=str(_GOLD["formId"]),
        endpoint_marker=str(_GOLD["endpoint"]),
    )
    assert result["confirmed"] is False
    assert result["reason"] == "rea_not_confirmed"


def test_confirm_marks_cleanup_incomplete_as_env_unavailable(tmp_path, monkeypatch):
    """REA cleanup_incomplete / EPERM 是环境故障，不得记成录包内容未通过。"""
    import adapters.rea as rea_mod
    import subprocess

    har = tmp_path / "y.har"
    har.write_text(
        json.dumps(_minimal_har_doc(endpoint=str(_GOLD["endpoint"])), ensure_ascii=False),
        encoding="utf-8",
    )

    def _fake_run(cmd, **_kwargs):
        out = json.dumps(
            {
                "code": "cleanup_incomplete",
                "category": "execution_failure",
                "message": "Provider cleanup could not be fully confirmed.",
                "details": {
                    "diagnostics": {
                        "reason": "process table could not be inspected: spawn EPERM",
                    }
                },
            },
            ensure_ascii=False,
        )
        return subprocess.CompletedProcess(cmd, 1, stdout=out, stderr="")

    monkeypatch.setattr(rea_mod, "resolve_rea_bin", lambda _cfg=None: "/bin/echo")
    monkeypatch.setattr(rea_mod.subprocess, "run", _fake_run)
    result = confirm_har_with_rea(
        har,
        form_id=str(_GOLD["formId"]),
        endpoint_marker=str(_GOLD["endpoint"]),
    )
    assert result["confirmed"] is False
    assert result["reason"] == "rea_env_unavailable"
    assert "cleanup_incomplete" in str(result.get("detail") or "")

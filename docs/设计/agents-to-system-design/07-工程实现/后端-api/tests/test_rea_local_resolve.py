"""本地 REA：自动发现回填；配置优先；受控取证 mock。"""

from __future__ import annotations

import base64
import gzip
import json
from pathlib import Path
from urllib.parse import quote

from adapters.rea.capture_scenario import (
    build_har_post_text,
    capture_form_scenario,
    decode_kingdee_ap_value,
    match_form_traffic,
)
from adapters.rea.local_config import (
    ensure_rea_local_autodiscover,
    resolve_rea_bin,
    save_rea_local,
)


def _block_discover(monkeypatch):
    monkeypatch.setattr("adapters.rea.local_config.shutil.which", lambda _name: None)
    monkeypatch.setattr("adapters.rea.local_config._npm_global_rea", lambda: None)
    monkeypatch.setattr("adapters.rea.local_config._ensure_npx_rea_shim", lambda: None)
    monkeypatch.setattr("adapters.rea.local_config.discover_chrome", lambda: None)
    monkeypatch.setattr(
        "adapters.rea.local_config.discover_rea_bin",
        lambda: (None, "missing"),
    )


def test_resolve_prefers_configured_bin(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    fake = tmp_path / "my-rea"
    fake.write_text("#!/bin/sh\necho ok\n", encoding="utf-8")
    fake.chmod(0o755)
    save_rea_local({"rea_bin": str(fake)})
    assert resolve_rea_bin() == str(fake.resolve())


def test_resolve_skips_npx_shim_when_real_rea_exists(tmp_path, monkeypatch):
    """配置若是工作区 npx shim，优先用 PATH/本机正式 rea。"""
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    ws = tmp_path / "ws" / "meta" / "bin"
    ws.mkdir(parents=True)
    shim = ws / "rea"
    shim.write_text("#!/bin/sh\necho shim\n", encoding="utf-8")
    shim.chmod(0o755)
    save_rea_local({"rea_bin": str(shim)})
    real = tmp_path / "bin" / "rea"
    real.parent.mkdir(parents=True)
    real.write_text("#!/bin/sh\necho real\n", encoding="utf-8")
    real.chmod(0o755)
    monkeypatch.setenv("PATH", str(real.parent))
    monkeypatch.setattr("adapters.rea.local_config._npm_global_rea", lambda: None)
    monkeypatch.setattr("adapters.rea.local_config._ensure_npx_rea_shim", lambda: None)
    assert resolve_rea_bin() == str(real.resolve())


def test_resolve_falls_back_to_path(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    save_rea_local({"rea_bin": ""})
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake = bin_dir / "rea"
    fake.write_text("#!/bin/sh\necho 1\n", encoding="utf-8")
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_dir))
    monkeypatch.setattr("adapters.rea.local_config._npm_global_rea", lambda: None)
    monkeypatch.setattr("adapters.rea.local_config._ensure_npx_rea_shim", lambda: None)
    assert resolve_rea_bin() == str(fake)


def test_resolve_none_when_missing(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    save_rea_local({"rea_bin": ""})
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    (tmp_path / "empty").mkdir()
    _block_discover(monkeypatch)
    assert resolve_rea_bin() is None


def test_resolve_configured_missing_falls_back_discover(tmp_path, monkeypatch):
    """配置失效时自动发现 PATH，不卡死。"""
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    save_rea_local({"rea_bin": str(tmp_path / "no-such-rea")})
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake = bin_dir / "rea"
    fake.write_text("#!/bin/sh\necho 1\n", encoding="utf-8")
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_dir))
    monkeypatch.setattr("adapters.rea.local_config._npm_global_rea", lambda: None)
    monkeypatch.setattr("adapters.rea.local_config._ensure_npx_rea_shim", lambda: None)
    assert resolve_rea_bin() == str(fake)


def test_autodiscover_fills_chrome_and_cdp(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    save_rea_local({"rea_bin": "", "chrome_executable": "", "cdp_endpoint": ""})
    chrome = tmp_path / "Chrome"
    chrome.write_text("x", encoding="utf-8")
    monkeypatch.setattr("adapters.rea.local_config.discover_chrome", lambda: str(chrome))
    monkeypatch.setattr(
        "adapters.rea.local_config.discover_rea_bin",
        lambda: (str(chrome), "test"),
    )
    monkeypatch.setattr(
        "adapters.rea.local_config.discover_cdp_endpoint",
        lambda: "http://127.0.0.1:9222",
    )
    cfg = ensure_rea_local_autodiscover(persist=True)
    assert cfg["chrome_executable"] == str(chrome)
    assert cfg["cdp_endpoint"] == "http://127.0.0.1:9222"
    assert cfg["rea_bin"] == str(chrome)


def test_capture_mock_writes_har(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    har_src = tmp_path / "src.har"
    har_src.write_text(
        json.dumps(
            {
                "log": {
                    "entries": [
                        {
                            "request": {
                                "method": "POST",
                                "url": "http://h/x",
                                "postData": {
                                    "text": json.dumps(
                                        {"data": {"FormId": "BD_Operator", "FieldKeys": "FNumber"}}
                                    )
                                },
                            }
                        }
                    ]
                }
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("ARW_REA_CAPTURE_MOCK_HAR", str(har_src))
    out = tmp_path / "har"
    result = capture_form_scenario(
        verb="lookup_op",
        form_id="BD_Operator",
        web_url="http://example.com",
        web_user="u",
        web_password="p",
        har_dir=out,
    )
    assert result["ok"] is True
    assert Path(result["har"]).is_file()
    assert "BD_Operator" in Path(result["har"]).read_text(encoding="utf-8")


def test_capture_chrome_or_cdp_required(tmp_path, monkeypatch):
    """无 Chrome 且 prefer_connect=False 时，不再走易超时的 rea/npx 场景。"""
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.delenv("ARW_REA_CAPTURE_MOCK_HAR", raising=False)
    save_rea_local({"rea_bin": "", "scenario_enabled": True, "cdp_endpoint": "", "prefer_connect": False})
    _block_discover(monkeypatch)
    monkeypatch.setattr("adapters.rea.capture_scenario.cdp_reachable", lambda _ep: False)
    result = capture_form_scenario(
        verb="lookup_op",
        form_id="BD_Operator",
        web_url="http://example.com",
        web_user="u",
        web_password="p",
        har_dir=tmp_path / "har",
    )
    assert result["ok"] is False
    assert result["reason"] == "chrome_or_cdp_required"


def test_ensure_debug_chrome_kills_then_relaunches(tmp_path, monkeypatch):
    """已有调试 Chrome 时先 kill 再拉起，不复用旧窗口。"""
    import time as time_mod

    from adapters.rea.local_config import ensure_debug_chrome

    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    chrome = tmp_path / "Google Chrome"
    chrome.write_text("x", encoding="utf-8")
    killed: list[dict] = []
    monkeypatch.setattr(
        "adapters.rea.local_config._kill_debug_chrome",
        lambda **kw: killed.append(kw) or {"killed": 1, "pids": [1]},
    )
    # kill 后不可达，Popen 后可达
    state = {"n": 0}

    def reachable(_ep: str) -> bool:
        state["n"] += 1
        return state["n"] >= 2

    monkeypatch.setattr("adapters.rea.local_config.cdp_reachable", reachable)
    pops: list[list] = []

    class _Popen:
        def __init__(self, args, **_kwargs):
            pops.append(list(args))

    monkeypatch.setattr("adapters.rea.local_config.subprocess.Popen", _Popen)
    monkeypatch.setattr(time_mod, "sleep", lambda _s: None)

    out = ensure_debug_chrome(
        chrome_executable=str(chrome),
        cdp_endpoint="http://127.0.0.1:9222",
        wait_seconds=3,
    )
    assert killed, "应先 kill 旧调试 Chrome"
    assert pops, "应重新 Popen 拉起"
    assert out["ok"] is True
    assert out["launched"] is True
    assert "--remote-debugging-port=9222" in pops[0]


def test_capture_auto_boots_chrome_when_cdp_down(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.delenv("ARW_REA_CAPTURE_MOCK_HAR", raising=False)
    chrome = tmp_path / "Chrome"
    chrome.write_text("x", encoding="utf-8")
    save_rea_local(
        {
            "rea_bin": "",
            "chrome_executable": str(chrome),
            "cdp_endpoint": "http://127.0.0.1:9222",
            "prefer_connect": True,
            "scenario_enabled": True,
        }
    )
    monkeypatch.setattr(
        "adapters.rea.capture_scenario.ensure_debug_chrome",
        lambda **_k: {"ok": False, "reason": "chrome_launch_failed", "detail": "boom"},
    )
    result = capture_form_scenario(
        verb="lookup_op",
        form_id="BD_Operator",
        web_url="http://example.com",
        web_user="u",
        web_password="p",
        har_dir=tmp_path / "har",
    )
    assert result["ok"] is False
    assert result["reason"] == "chrome_launch_failed"


def _gzip_b64(text: str) -> str:
    return base64.b64encode(gzip.compress(text.encode("utf-8"))).decode("ascii")


def test_decode_kingdee_ap_value_roundtrip():
    enc = _gzip_b64("BD_OPERATOR")
    assert decode_kingdee_ap_value(enc) == "BD_OPERATOR"
    assert decode_kingdee_ap_value(quote(enc)) == "BD_OPERATOR"


def test_match_form_traffic_prefers_decoded_ap_over_blind():
    post = json.dumps(
        {
            "ap0": _gzip_b64("FormMetaDataService"),
            "ap1": _gzip_b64("BD_OPERATOR"),
            "ap2": _gzip_b64("GetDynamicFormConfig"),
        }
    )
    hit = match_form_traffic(
        form_id="BD_OPERATOR",
        url="http://x/Kingdee.BOS.ServiceFacade.ServicesStub.DynamicForm.DynamicFormService.Call.common.kdsvc",
        post_data=post,
    )
    assert hit["matched"] is True
    assert hit["kind"] == "decoded_ap"


def test_match_form_traffic_dynamic_is_candidate_not_primary():
    hit = match_form_traffic(
        form_id="BD_OPERATOR",
        url="http://x/DynamicFormService.Call.common.kdsvc",
        post_data='{"ap0":"nope"}',
    )
    assert hit["matched"] is False
    assert hit["kind"] == "window_dynamic_candidate"


def test_build_har_post_text_contains_plain_form_id():
    text = build_har_post_text(
        form_id="BD_OPERATOR",
        url="http://example/kdsvc",
        raw_post='{"ap1":"x"}',
        match={"kind": "decoded_ap", "field_keys": "", "decoded_blob": "BD_OPERATOR"},
    )
    body = json.loads(text)
    assert body["FormId"] == "BD_OPERATOR"
    assert "FormId" in text
    assert body["FieldKeys"]  # 可猜测补齐，供下游 observe

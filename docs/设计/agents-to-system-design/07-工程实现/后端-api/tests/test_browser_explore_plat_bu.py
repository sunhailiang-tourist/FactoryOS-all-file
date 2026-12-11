"""
PLAT-BU-v1.0.2 离线验收：开关 / LLM·CDP 预检 / 轨迹 schema / CDP 锁 / 中转仓。

不依赖真实 Chrome Agent 跑通（那是手工 W2）；禁止假绿。
"""

from __future__ import annotations

import json
import os
from pathlib import Path

# os 用于 CDP 锁属主 pid 测例

import pytest

from adapters.browser_use.config import PINNED_BROWSER_USE_VERSION, feature_enabled
from adapters.browser_use.errors import ExploreError, INFRA_CDP_UNAVAILABLE, LLM_UNAVAILABLE
from adapters.browser_use.infra_gate import check_llm, preflight
from adapters.browser_use.schemas import business_full_success, validate_explore_trace
from adapters.browser_use.session_broker import CdpLease
from adapters.browser_use.trace_writer import assemble_trace, write_trace
from adapters.browser_use.transfer_staging import stage_handoff


def test_pinned_version():
    assert PINNED_BROWSER_USE_VERSION == "1.0.2"


def test_feature_default_on(monkeypatch):
    # 解封 + ENABLED 未写：看实现默认（封存优先关）
    monkeypatch.setenv("ARW_BU_SEALED", "0")
    monkeypatch.setenv("ARW_BROWSER_EXPLORE_ENABLED", "1")
    assert feature_enabled() is True
    monkeypatch.setenv("ARW_BROWSER_EXPLORE_ENABLED", "0")
    assert feature_enabled() is False
    monkeypatch.setenv("ARW_BU_SEALED", "1")
    monkeypatch.setenv("ARW_BROWSER_EXPLORE_ENABLED", "1")
    assert feature_enabled() is False


def test_llm_preflight_requires_model_and_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ExploreError) as ei:
        check_llm({"provider": "openai_compatible", "model": "", "api_key_env": "OPENAI_API_KEY"})
    assert ei.value.code == LLM_UNAVAILABLE

    with pytest.raises(ExploreError) as ei2:
        check_llm({"model": "gpt-test", "api_key_env": "OPENAI_API_KEY"})
    assert ei2.value.code == LLM_UNAVAILABLE

    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    ok = check_llm({"model": "gpt-test", "api_key_env": "OPENAI_API_KEY"})
    assert ok["has_api_key"] is True


def test_llm_rejects_non_http_provider():
    with pytest.raises(ExploreError) as ei:
        check_llm({"provider": "cursor_chat", "model": "x", "api_key": "k"})
    assert ei.value.code == LLM_UNAVAILABLE


def test_llm_cursor_provider_is_shared_byok(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    ok = check_llm({"provider": "cursor", "model": "gpt-4o"})
    assert ok["provider"] == "cursor"
    assert ok["shared_with_cursor_byok"] is True
    assert ok["model"] == "gpt-4o"


def test_adapter_dotenv_llm_model_base_url_api_key(tmp_path, monkeypatch):
    from adapters.browser_use import config as bu_config

    env_file = tmp_path / ".env"
    env_file.write_text(
        "LLM_MODEL=GLM-5.3-Flash\n"
        "BASE_URL=https://open.bigmodel.cn/api/paas/v4/\n"
        "API_KEY=sk-test-dotenv\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(bu_config, "_ADAPTER_ENV_PATH", env_file)
    monkeypatch.setattr(bu_config, "_ADAPTER_DOTENV_LOADED", False)
    for k in (
        "ARW_BROWSER_EXPLORE_LLM_MODEL",
        "OPENAI_MODEL",
        "ARW_BROWSER_EXPLORE_LLM_BASE_URL",
        "OPENAI_BASE_URL",
        "OPENAI_API_KEY",
        "ARW_BROWSER_EXPLORE_LLM_PROVIDER",
    ):
        monkeypatch.delenv(k, raising=False)

    cfg = bu_config.llm_env_config()
    assert cfg["model"] == "glm-5.3-flash"
    assert cfg["base_url"] == "https://open.bigmodel.cn/api/paas/v4"
    assert cfg["api_key"] == "sk-test-dotenv"
    assert cfg["provider"] == "openai_compatible"
    check_llm(cfg)


def test_cdp_preflight_down(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    with pytest.raises(ExploreError) as ei:
        preflight(
            {
                "browser": {"cdp_url": "http://127.0.0.1:1"},
                "llm": {"model": "gpt-test", "api_key_env": "OPENAI_API_KEY"},
            }
        )
    assert ei.value.code == INFRA_CDP_UNAVAILABLE


def test_trace_schema_and_business_success():
    trace = assemble_trace(
        job_id="j1",
        leaf_ref={"project_id": "p"},
        status="completed",
        error_code=None,
        browser={"cdp_url": "http://127.0.0.1:9222", "attached": True},
        phases=[{"name": "enter", "ok": True}],
        controls_found=[{"name": "新增", "role": "button", "locator": {}}],
        steps=[
            {
                "step_id": "s1",
                "phase": "crud",
                "action": "click",
                "intent": "create",
                "locator": {"kind": "role", "value": "button"},
                "ok": True,
                "url_after": "https://example.com",
                "note": "",
            }
        ],
        workspace_ref="/tmp/ws",
        success=True,
    )
    assert validate_explore_trace(trace) == []
    assert business_full_success(trace) is True
    trace["success"] = False
    assert business_full_success(trace) is False


def test_cdp_lease_exclusive(tmp_path, monkeypatch):
    from adapters.browser_use import config as cfg

    monkeypatch.setattr(cfg, "workspace_meta_dir", lambda: tmp_path)
    # 属主 job 仍标记 running + 当前进程 pid → 第二把锁拒绝
    jobs = tmp_path / "browser_explore" / "jobs"
    jobs.mkdir(parents=True)
    (jobs / "job-a.json").write_text(
        json.dumps({"job_id": "job-a", "status": "running", "worker_pid": os.getpid()}),
        encoding="utf-8",
    )
    a = CdpLease("http://127.0.0.1:9222", "job-a")
    a.acquire()
    b = CdpLease("http://127.0.0.1:9222", "job-b")
    with pytest.raises(ExploreError) as ei:
        b.acquire()
    assert ei.value.code == "explore_cdp_busy"
    a.release()
    b.acquire()
    b.release()


def test_cdp_lease_takes_over_dead_owner(tmp_path, monkeypatch):
    from adapters.browser_use import config as cfg

    monkeypatch.setattr(cfg, "workspace_meta_dir", lambda: tmp_path)
    jobs = tmp_path / "browser_explore" / "jobs"
    jobs.mkdir(parents=True)
    (jobs / "dead-owner.json").write_text(
        json.dumps({"job_id": "dead-owner", "status": "failed", "worker_pid": 99999999}),
        encoding="utf-8",
    )
    locks = tmp_path / "browser_explore" / "locks"
    locks.mkdir(parents=True)
    lock = locks / "http___127_0_0_1_9222.lock"
    lock.write_text(
        json.dumps({"job_id": "dead-owner", "acquired_at": 1, "pid": 99999999}),
        encoding="utf-8",
    )
    b = CdpLease("http://127.0.0.1:9222", "job-new")
    b.acquire()
    b.release()


def test_write_trace_and_rea_transfer(tmp_path):
    leaf = tmp_path / "leaf"
    leaf.mkdir()
    trace = assemble_trace(
        job_id="j2",
        leaf_ref={},
        status="failed",
        error_code=INFRA_CDP_UNAVAILABLE,
        browser={"cdp_url": "x", "attached": False},
        phases=[],
        controls_found=[],
        steps=[],
        workspace_ref=None,
        success=False,
    )
    path = write_trace(leaf, trace)
    assert path.is_file()
    handoff = stage_handoff(leaf)
    assert handoff.is_file()
    data = json.loads(handoff.read_text(encoding="utf-8"))
    assert data["schema_version"] == "bu.rea_handoff.v1"
    assert data.get("qualified") is False
    assert "nav_path_hints" in data
    assert (leaf / "browser_use" / "v1" / "rea_transfer" / "README.md").is_file()


def test_rea_transfer_adapter_readme_exists():
    root = Path(__file__).resolve().parents[1] / "adapters" / "browser_use" / "rea_transfer"
    assert (root / "README.md").is_file()
    assert (root / "handoff.schema.json").is_file()


def test_port_feature_off(monkeypatch, tmp_path):
    monkeypatch.setenv("ARW_BU_SEALED", "0")
    monkeypatch.setenv("ARW_BROWSER_EXPLORE_ENABLED", "0")
    from adapters.browser_use.port import start

    with pytest.raises(ExploreError) as ei:
        start({"leaf_ref": {"artifact_root": str(tmp_path)}})
    assert ei.value.code == "explore_feature_off"


def test_port_preflight_writes_honest_trace(monkeypatch, tmp_path):
    monkeypatch.setenv("ARW_BU_SEALED", "0")
    monkeypatch.setenv("ARW_BROWSER_EXPLORE_ENABLED", "1")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    from adapters.browser_use.port import start

    job = start(
        {
            "leaf_ref": {"artifact_root": str(tmp_path / "leaf")},
            "browser": {"cdp_url": "http://127.0.0.1:1"},
            "llm": {"model": "gpt-test"},
        }
    )
    assert job["status"] == "infra_unavailable"
    assert job["error_code"] == INFRA_CDP_UNAVAILABLE
    trace_path = Path(job["artifact_ref"])
    assert trace_path.is_file()
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    assert trace["error_code"] == INFRA_CDP_UNAVAILABLE
    assert business_full_success(trace) is False


def test_reap_stale_marks_dead_pid_running_job(tmp_path, monkeypatch):
    from adapters.browser_use import port as bu_port

    monkeypatch.setattr(bu_port, "jobs_dir", lambda: tmp_path)
    job = {
        "job_id": "dead-1",
        "status": "running",
        "worker_pid": 99999999,
        "created_at": "2020-01-01T00:00:00+00:00",
        "updated_at": "2020-01-01T00:00:00+00:00",
        "heartbeat_at": "2020-01-01T00:00:00+00:00",
    }
    (tmp_path / "dead-1.json").write_text(json.dumps(job), encoding="utf-8")
    out = bu_port.reap_stale_job(job)
    assert out["status"] == "failed"
    assert out["phase"] == "reaped_stale"
    assert "僵尸" in str(out.get("note") or "")
    disk = json.loads((tmp_path / "dead-1.json").read_text(encoding="utf-8"))
    assert disk["status"] == "failed"


def test_start_uses_subprocess_worker(monkeypatch, tmp_path):
    """工程门禁：start 必须拉起子进程，禁止 daemon 线程随父退出而亡。"""
    monkeypatch.setenv("ARW_BU_SEALED", "0")
    monkeypatch.setenv("ARW_BROWSER_EXPLORE_ENABLED", "1")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    from adapters.browser_use import port as bu_port

    monkeypatch.setattr(bu_port, "jobs_dir", lambda: tmp_path)
    monkeypatch.setattr(
        bu_port,
        "preflight",
        lambda spec: {"cdp": {"probe_ok": True}, "llm": {"has_api_key": True}},
    )

    class FakeProc:
        pid = 424242

    called: dict[str, object] = {}

    def fake_spawn(job_id: str):
        called["job_id"] = job_id
        return FakeProc()

    monkeypatch.setattr(bu_port, "_spawn_worker", fake_spawn)
    leaf = tmp_path / "leaf"
    leaf.mkdir()
    job = bu_port.start(
        {
            "leaf_ref": {"artifact_root": str(leaf)},
            "browser": {"cdp_url": "http://127.0.0.1:9222"},
            "llm": {"model": "gpt-test", "api_key": "sk-test"},
        }
    )
    assert job["status"] == "running"
    assert job["worker_mode"] == "subprocess"
    assert job["worker_pid"] == 424242
    assert called.get("job_id") == job["job_id"]

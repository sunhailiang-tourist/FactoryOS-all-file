"""
BrowserExplorePort。

作用：start / status / cancel / fetch_artifact；功能开关与叶路径解析。
业务关联：平台级独立摸路 Job；**子进程 Worker** 执行，父进程退出不影响跑完。
上游：HTTP controller · kick_for_leaf。
下游：job_worker 子进程 · infra_gate · phase_runner · jobs 落盘。
关联文档：PLAT-BU-v1.0.2 §2 · §5 M5。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from adapters.browser_use.config import (
    artifact_v1_dir,
    feature_enabled,
    jobs_dir,
    load_adapter_dotenv,
    merge_explore_spec,
)
from adapters.browser_use.errors import (
    EXPLORE_CANCELLED,
    EXPLORE_FEATURE_OFF,
    EXPLORE_LEAF_UNRESOLVED,
    ExploreError,
)
from adapters.browser_use.infra_gate import preflight
from adapters.browser_use.trace_writer import assemble_trace, write_trace
from adapters.browser_use.transfer_staging import stage_handoff
from app.platform.workspace import capability_function_dir, workspace_root

# 心跳超过该秒数且进程已死 → 判僵尸
HEARTBEAT_STALE_SEC = 90.0
# 从未心跳且创建超过该秒数 → 启动失败/未拉起
START_GRACE_SEC = 45.0


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parse_ts(raw: str | None) -> float | None:
    if not raw:
        return None
    try:
        return datetime.fromisoformat(str(raw).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _job_path(job_id: str) -> Path:
    return jobs_dir() / f"{job_id}.json"


def _write_job(job: dict[str, Any]) -> None:
    from adapters.browser_use.explore_brief import strip_secrets

    path = _job_path(str(job["job_id"]))
    safe = strip_secrets(job)
    # spec.llm.api_key / target.credentials.password 不得落盘
    path.write_text(json.dumps(safe, ensure_ascii=False, indent=2), encoding="utf-8")


def _read_job(job_id: str) -> dict[str, Any] | None:
    path = _job_path(job_id)
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _pid_alive(pid: int | None) -> bool:
    """
    功能：判断 worker_pid 是否仍存活。

    业务含义：父进程退出后子进程应仍活；若 pid 死而 status=running → 僵尸。
    """
    if not pid or int(pid) <= 0:
        return False
    try:
        os.kill(int(pid), 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def _api_root() -> Path:
    """后端-api 根（保证 -m adapters.browser_use.job_worker 可 import）。"""
    return Path(__file__).resolve().parents[2]


def _worker_log_path(job_id: str) -> Path:
    return jobs_dir() / f"{job_id}.worker.log"


def reap_stale_job(job: dict[str, Any]) -> dict[str, Any]:
    """
    功能：对单个 running Job 做僵尸回收（写回磁盘）。

    业务含义：心跳停 + 进程死 / 启动宽限过期 → failed，禁止永久 running。
    """
    if str(job.get("status") or "") != "running":
        return job
    now = datetime.now(timezone.utc).timestamp()
    pid = job.get("worker_pid")
    try:
        pid_i = int(pid) if pid is not None else None
    except (TypeError, ValueError):
        pid_i = None
    alive = _pid_alive(pid_i)
    hb = _parse_ts(str(job.get("heartbeat_at") or "") or None)
    created = _parse_ts(str(job.get("created_at") or "") or None) or now
    reason = None
    if pid_i and not alive:
        reason = f"worker_pid={pid_i} 已退出但仍为 running（僵尸回收）"
    elif hb is not None and (now - hb) > HEARTBEAT_STALE_SEC and not alive:
        reason = f"心跳超时 >{int(HEARTBEAT_STALE_SEC)}s 且进程未存活"
    elif hb is None and (now - created) > START_GRACE_SEC and not alive:
        reason = f"启动后 {int(START_GRACE_SEC)}s 内无心跳且无存活 worker"
    if not reason:
        job = dict(job)
        job["worker_alive"] = alive
        return job
    job = dict(job)
    job["status"] = "failed"
    job["error_code"] = "explore_agent_failed"
    job["note"] = reason
    job["worker_alive"] = False
    job["updated_at"] = _now()
    job["phase"] = "reaped_stale"
    _write_job(job)
    return job


def reap_stale_running_jobs() -> int:
    """功能：扫描 jobs 目录，回收僵尸 running。返回回收个数。"""
    n = 0
    for path in jobs_dir().glob("*.json"):
        if path.name.endswith(".worker.log"):
            continue
        try:
            job = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if str(job.get("status") or "") != "running":
            continue
        before = job.get("updated_at")
        after = reap_stale_job(job)
        if after.get("status") != "running" or after.get("updated_at") != before:
            if after.get("status") == "failed" and after.get("phase") == "reaped_stale":
                n += 1
    return n


def resolve_leaf_dir(leaf_ref: dict[str, Any]) -> Path:
    """
    功能：解析叶盘根目录。

    支持：artifact_root 绝对路径 | leaf_path 相对工作区 |
    project_name+module_name+function_name。
    """
    if not isinstance(leaf_ref, dict):
        raise ExploreError(EXPLORE_LEAF_UNRESOLVED, "leaf_ref 无效")
    art = str(leaf_ref.get("artifact_root") or "").strip()
    if art:
        p = Path(art)
        if not p.is_dir():
            p.mkdir(parents=True, exist_ok=True)
        return p
    rel = str(leaf_ref.get("leaf_path") or "").strip()
    if rel:
        p = workspace_root() / rel
        p.mkdir(parents=True, exist_ok=True)
        return p
    project_name = str(leaf_ref.get("project_name") or "").strip()
    module_name = str(leaf_ref.get("module_name") or "").strip()
    function_name = str(leaf_ref.get("function_name") or "").strip()
    if project_name and module_name and function_name:
        return capability_function_dir(
            project_name=project_name,
            module_name=module_name,
            function_name=function_name,
        )
    raise ExploreError(
        EXPLORE_LEAF_UNRESOLVED,
        "无法解析叶目录：需要 artifact_root / leaf_path / (project_name+module_name+function_name)",
    )


def kick_for_leaf(
    *,
    leaf_dir: Path | str,
    project_id: str | None = None,
    path_names: dict[str, Any] | None = None,
    hints: list[str] | None = None,
    start_url: str | None = None,
) -> dict[str, Any]:
    """
    功能：业务叶默认介入——按叶盘直接 start 摸路（失败只返回摘要，不抛穿调用方）。

    业务含义：叶逆向等主流程收尾时调用；开关关 / 预检失败均诚实写入返回值。
    """
    if not feature_enabled():
        return {"skipped": True, "reason": "feature_off"}
    names = dict(path_names or {})
    leaf_ref: dict[str, Any] = {"artifact_root": str(leaf_dir)}
    if project_id:
        leaf_ref["project_id"] = project_id
    for k in ("project_name", "module_name", "function_name"):
        if names.get(k):
            leaf_ref[k] = names[k]
    target: dict[str, Any] = {}
    if hints:
        target["hints"] = [str(h) for h in hints if str(h).strip()]
    if start_url:
        target["start_url"] = str(start_url).strip()
    try:
        job = start({"leaf_ref": leaf_ref, "target": target})
        return {
            "skipped": False,
            "job_id": job.get("job_id"),
            "status": job.get("status"),
            "error_code": job.get("error_code"),
            "artifact_ref": job.get("artifact_ref"),
            "worker_pid": job.get("worker_pid"),
        }
    except ExploreError as exc:
        return {
            "skipped": False,
            "ok": False,
            "error_code": exc.code,
            "message": exc.message,
        }
    except Exception as exc:  # noqa: BLE001 — 不挡主业务
        return {"skipped": False, "ok": False, "error": type(exc).__name__, "message": str(exc)[:240]}


def _spawn_worker(
    job_id: str,
    *,
    extra_env: dict[str, str] | None = None,
) -> subprocess.Popen[Any]:
    """
    功能：拉起 job_worker 子进程（与 API 同进程组）。

    业务含义：API 关闭/重启时一并停跑（不再 start_new_session 孤儿化）。
    extra_env：池槽私有凭据（仅注入子进程，不落盘）。
    """
    load_adapter_dotenv()
    api_root = _api_root()
    log_path = _worker_log_path(job_id)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    # 保证子进程能 import adapters / app
    py_path = str(api_root)
    prev = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = py_path if not prev else f"{py_path}{os.pathsep}{prev}"
    if extra_env:
        for k, v in extra_env.items():
            if v is not None:
                env[str(k)] = str(v)
    log_f = open(log_path, "a", encoding="utf-8")  # noqa: SIM115 — 交由子进程生命周期
    try:
        proc = subprocess.Popen(
            [sys.executable, "-m", "adapters.browser_use.job_worker", job_id],
            cwd=str(api_root),
            env=env,
            stdout=log_f,
            stderr=subprocess.STDOUT,
            # 与 API 同会话：关服务/杀进程组时 worker 一并收到信号
            start_new_session=False,
            close_fds=True,
        )
    except Exception:
        log_f.close()
        raise
    # 父进程不关 log_f 的写入端会泄漏；子进程已 dup，父侧可关
    try:
        log_f.close()
    except OSError:
        pass
    return proc


def start(explore_spec: dict[str, Any]) -> dict[str, Any]:
    """
    功能：启动摸路 Job（**独立子进程**执行，非 daemon 线程）。

    返回：job 摘要（running / infra_unavailable）。
    """
    load_adapter_dotenv()
    if not feature_enabled():
        raise ExploreError(EXPLORE_FEATURE_OFF, "browser_explore 已显式关闭（ARW_BROWSER_EXPLORE_ENABLED=0）")

    reap_stale_running_jobs()

    spec = merge_explore_spec(explore_spec)
    if spec.get("_project_enabled") is False:
        raise ExploreError(EXPLORE_FEATURE_OFF, "项目级 browser_explore.enabled=false")

    leaf_dir = resolve_leaf_dir(dict(spec.get("leaf_ref") or {}))
    # 预检（CDP+LLM）——失败直接诚实，不启 worker
    try:
        infra = preflight(spec)
    except ExploreError as exc:
        job_id = str(uuid.uuid4())
        status_name = (
            "infra_unavailable"
            if exc.code.startswith("infra_") or exc.code == "llm_unavailable"
            else "failed"
        )
        trace = assemble_trace(
            job_id=job_id,
            leaf_ref=dict(spec.get("leaf_ref") or {}),
            status=status_name,
            error_code=exc.code,
            browser={"cdp_url": (spec.get("browser") or {}).get("cdp_url"), "attached": False},
            phases=[],
            controls_found=[],
            steps=[],
            workspace_ref=None,
            success=False,
            note=exc.message,
        )
        write_trace(leaf_dir, trace)
        stage_handoff(leaf_dir)
        job = {
            "job_id": job_id,
            "type": "browser_explore",
            "status": status_name,
            "error_code": exc.code,
            "created_at": _now(),
            "updated_at": _now(),
            "leaf_dir": str(leaf_dir),
            "artifact_ref": str(artifact_v1_dir(leaf_dir) / "explore_trace.json"),
            "cancel_requested": False,
            "infra": None,
            "spec": spec,
            "worker_mode": "none",
        }
        _write_job(job)
        return job

    job_id = str(uuid.uuid4())
    # 池槽凭据只进子进程 env，不进 Job JSON
    worker_env = dict(spec.pop("_worker_env", None) or {})
    pool_slot_meta = dict(spec.pop("_pool_slot", None) or {})
    job: dict[str, Any] = {
        "job_id": job_id,
        "type": "browser_explore",
        "status": "running",
        "error_code": None,
        "created_at": _now(),
        "updated_at": _now(),
        "leaf_dir": str(leaf_dir),
        "artifact_ref": str(artifact_v1_dir(leaf_dir) / "explore_trace.json"),
        "cancel_requested": False,
        "infra": infra,
        "spec": spec,
        "worker_mode": "subprocess",
        "worker_pid": None,
        "heartbeat_at": None,
        "worker_log": str(_worker_log_path(job_id)),
        "phase": "spawning",
        "pool_slot_id": pool_slot_meta.get("slot_id"),
        "pool_cdp_url": (spec.get("browser") or {}).get("cdp_url"),
    }
    _write_job(job)

    try:
        proc = _spawn_worker(job_id, extra_env=worker_env or None)
    except OSError as exc:
        job["status"] = "failed"
        job["error_code"] = "explore_agent_failed"
        job["note"] = f"无法拉起 worker 子进程: {exc}"
        job["updated_at"] = _now()
        job["phase"] = "spawn_failed"
        _write_job(job)
        return job

    job["worker_pid"] = proc.pid
    job["heartbeat_at"] = _now()
    job["updated_at"] = _now()
    job["phase"] = "spawned"
    _write_job(job)
    return job


def status(job_id: str) -> dict[str, Any]:
    """功能：读 Job 状态（顺带僵尸回收）；补齐中文说明。"""
    from adapters.browser_use.errors import humanize_explore_error

    job = _read_job(job_id)
    if not job:
        raise ExploreError("explore_agent_failed", f"job 不存在: {job_id}")
    job = reap_stale_job(job)
    note = job.get("note")
    # 旧 Job 可能没写 note：从叶盘 explore_trace 回填
    if not note and job.get("leaf_dir") and job.get("status") not in {"running", "queued"}:
        try:
            trace_path = Path(str(job["leaf_dir"])) / "browser_use" / "v1" / "explore_trace.json"
            if trace_path.is_file():
                trace = json.loads(trace_path.read_text(encoding="utf-8"))
                if isinstance(trace, dict):
                    note = trace.get("note") or note
                    if not job.get("error_code") and trace.get("error_code"):
                        job["error_code"] = trace.get("error_code")
        except (OSError, json.JSONDecodeError):
            pass
    if note and not job.get("note"):
        job["note"] = note
    job["message_zh"] = humanize_explore_error(
        str(job.get("error_code") or "") or None,
        str(note or "") or None,
    )
    return job


def cancel(job_id: str) -> dict[str, Any]:
    """功能：请求取消（phase 边界检查 cancel_requested）；尽量终止子进程。"""
    job = _read_job(job_id)
    if not job:
        raise ExploreError("explore_agent_failed", f"job 不存在: {job_id}")
    job["cancel_requested"] = True
    job["updated_at"] = _now()
    if job.get("status") == "running":
        job["error_code"] = EXPLORE_CANCELLED
        job["status"] = "cancelled"
        job["phase"] = "cancelled"
        job["note"] = job.get("note") or "已取消"
    _write_job(job)
    pid = job.get("worker_pid")
    try:
        pid_i = int(pid) if pid is not None else None
    except (TypeError, ValueError):
        pid_i = None
    if pid_i and _pid_alive(pid_i):
        try:
            os.kill(pid_i, 15)
        except OSError:
            pass
        # 短暂等待后强杀，避免关服务后仍占 CDP
        import time

        time.sleep(0.35)
        if _pid_alive(pid_i):
            try:
                os.kill(pid_i, 9)
            except OSError:
                pass
    return job


def stop_all_running_on_shutdown(*, reason: str = "API 关闭/重启，强制停跑") -> dict[str, Any]:
    """
    功能：关闭 API 时终止全部 running 摸路/补跑 Job，并中止进行中的缺口批次。

    业务含义：关服务 = 停跑；禁止 worker 孤儿继续占 CDP。
    上游：app.main lifespan shutdown。
    """
    # 先中止批次，避免 worker 收尾时 continue 再启下一条
    aborted_batches = 0
    try:
        from adapters.browser_use.cfm_gap_run import abort_all_running_batches

        aborted_batches = abort_all_running_batches(reason=reason)
    except Exception:  # noqa: BLE001
        aborted_batches = 0

    cancelled_jobs: list[str] = []
    for path in jobs_dir().glob("*.json"):
        try:
            job = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if str(job.get("status") or "") != "running":
            continue
        jid = str(job.get("job_id") or path.stem)
        try:
            job["cancel_requested"] = True
            job["status"] = "cancelled"
            job["error_code"] = EXPLORE_CANCELLED
            job["note"] = reason
            job["phase"] = "shutdown_stop"
            job["updated_at"] = _now()
            job["worker_alive"] = False
            _write_job(job)
            pid = job.get("worker_pid")
            try:
                pid_i = int(pid) if pid is not None else None
            except (TypeError, ValueError):
                pid_i = None
            if pid_i and _pid_alive(pid_i):
                try:
                    os.kill(pid_i, 15)
                except OSError:
                    pass
                import time

                time.sleep(0.2)
                if _pid_alive(pid_i):
                    try:
                        os.kill(pid_i, 9)
                    except OSError:
                        pass
            cancelled_jobs.append(jid)
        except Exception:  # noqa: BLE001 — 关闭路径尽力而为
            continue

    return {
        "cancelled_jobs": cancelled_jobs,
        "cancelled_count": len(cancelled_jobs),
        "aborted_batches": aborted_batches,
        "reason": reason,
    }


def fetch_artifact(job_id: str) -> dict[str, Any]:
    """功能：返回 explore_trace 内容（若已落盘）。"""
    job = status(job_id)
    path = Path(str(job.get("artifact_ref") or ""))
    if not path.is_file():
        return {"job": job, "trace": None}
    try:
        trace = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        trace = None
    return {"job": job, "trace": trace}

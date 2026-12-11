"""
BrowserExplore 独立子进程 Worker。

作用：按 job_id 执行摸路；写心跳；父进程退出后仍继续跑。
业务关联：解决 CLI/短生命周期调用方导致的 daemon 僵尸 Job。
上游：port.start 以 subprocess 拉起（python -m adapters.browser_use.job_worker）。
下游：phase_runner.run_explore · jobs 落盘。
关联文档：PLAT-BU-v1.0.2 §5 M5。
"""

from __future__ import annotations

import json
import sys
import threading
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HEARTBEAT_INTERVAL_SEC = 10.0


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _jobs_dir() -> Path:
    from adapters.browser_use.config import jobs_dir

    return jobs_dir()


def _job_path(job_id: str) -> Path:
    return _jobs_dir() / f"{job_id}.json"


def _read_job(job_id: str) -> dict[str, Any] | None:
    path = _job_path(job_id)
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _write_job(job: dict[str, Any]) -> None:
    path = _job_path(str(job["job_id"]))
    path.write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")


def _patch_job(job_id: str, **fields: Any) -> dict[str, Any] | None:
    cur = _read_job(job_id)
    if not cur:
        return None
    cur.update(fields)
    cur["updated_at"] = _now()
    _write_job(cur)
    return cur


def _heartbeat_loop(job_id: str, stop: threading.Event) -> None:
    """
    功能：周期写 heartbeat_at，证明 worker 仍活。

    业务含义：status/start 可据此收尸僵尸 running。
    """
    import os

    while not stop.wait(HEARTBEAT_INTERVAL_SEC):
        _patch_job(
            job_id,
            heartbeat_at=_now(),
            worker_pid=os.getpid(),
            worker_alive=True,
        )


def run_job(job_id: str) -> int:
    """
    功能：执行单个 explore Job（同步）。

    返回：进程退出码 0=写完终态；2=job 缺失；3=执行异常已落盘。
    """
    import atexit
    import os

    from adapters.browser_use.config import artifact_v1_dir, load_adapter_dotenv
    from adapters.browser_use.phase_runner import run_explore

    load_adapter_dotenv()
    job = _read_job(job_id)
    if not job:
        print(f"[browser_explore.worker] job missing: {job_id}", file=sys.stderr)
        return 2

    leaf_dir = Path(str(job.get("leaf_dir") or ""))
    spec = dict(job.get("spec") or {})
    stop = threading.Event()
    finished = {"ok": False}
    hb = threading.Thread(
        target=_heartbeat_loop,
        args=(job_id, stop),
        name=f"bu-hb-{job_id[:8]}",
        daemon=True,
    )
    _patch_job(
        job_id,
        status="running",
        worker_pid=os.getpid(),
        worker_mode="subprocess",
        heartbeat_at=_now(),
        worker_alive=True,
        phase="worker_started",
    )
    hb.start()

    def _atexit_fail() -> None:
        if finished["ok"]:
            return
        cur = _read_job(job_id)
        if cur and str(cur.get("status") or "") == "running":
            _patch_job(
                job_id,
                status="failed",
                error_code="explore_agent_failed",
                note="worker 进程退出时仍为 running（atexit 兜底，非假绿）",
                worker_alive=False,
                phase="atexit_reap",
                heartbeat_at=_now(),
            )

    atexit.register(_atexit_fail)

    def cancel_check() -> bool:
        j = _read_job(job_id)
        return bool(j and j.get("cancel_requested"))

    try:
        trace = run_explore(
            job_id=job_id,
            spec=spec,
            leaf_dir=leaf_dir,
            cancel_check=cancel_check,
        )
        from adapters.browser_use.errors import humanize_explore_error

        err_code = trace.get("error_code")
        note = trace.get("note")
        _patch_job(
            job_id,
            status=trace.get("status") or "failed",
            error_code=err_code,
            note=note,
            message_zh=humanize_explore_error(
                str(err_code) if err_code else None,
                str(note) if note else None,
            ),
            success=trace.get("success"),
            artifact_ref=str(artifact_v1_dir(leaf_dir) / "explore_trace.json"),
            worker_alive=False,
            phase="finished",
            heartbeat_at=_now(),
        )
        finished["ok"] = True
        return 0
    except Exception as exc:  # noqa: BLE001
        from adapters.browser_use.errors import humanize_explore_error

        note = f"{type(exc).__name__}: {exc}"
        tb = traceback.format_exc()[-2000:]
        _patch_job(
            job_id,
            status="failed",
            error_code="explore_agent_failed",
            note=note,
            message_zh=humanize_explore_error("explore_agent_failed", note),
            traceback_tail=tb,
            worker_alive=False,
            phase="worker_exception",
            heartbeat_at=_now(),
        )
        finished["ok"] = True
        print(tb, file=sys.stderr)
        return 3
    finally:
        stop.set()
        hb.join(timeout=2.0)


def main(argv: list[str] | None = None) -> int:
    """
    功能：CLI 入口。

    用法：python -m adapters.browser_use.job_worker <job_id>
    """
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in {"-h", "--help"}:
        print("usage: python -m adapters.browser_use.job_worker <job_id>", file=sys.stderr)
        return 2
    return run_job(str(args[0]).strip())


if __name__ == "__main__":
    raise SystemExit(main())

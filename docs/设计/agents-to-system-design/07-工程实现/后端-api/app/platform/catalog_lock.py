"""
项目目录 Job 互斥锁（文件锁）。

作用：禁止 discover / L1 并发互踩，避免半截目录与 database is locked。
上游：discover_map · run_structure_precheck。下游：catalog_dir 落盘。
"""

from __future__ import annotations

import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from app.platform.errors import ArwError
from app.platform.workspace import catalog_dir


@contextmanager
def catalog_job_lock(project_id: str, job: str, *, stale_sec: int = 7200) -> Iterator[Path]:
    """
    独占项目目录 Job。

    stale_sec：超时视为僵尸锁可抢（防进程崩溃永久卡死）。
    """
    d = catalog_dir(project_id)
    path = d / f".job_{job}.lock"
    payload = f"pid={os.getpid()} job={job} ts={time.time():.0f}\n"
    # 非阻塞试占；已存在且未过期 → 冲突
    if path.exists():
        try:
            age = time.time() - path.stat().st_mtime
        except OSError:
            age = stale_sec + 1
        if age < stale_sec:
            raise ArwError(
                "ARW_CONFLICT",
                f"项目正在执行「{job}」，请等待完成后再试（避免并发踩目录）",
                data={"job": job, "lock": str(path), "age_sec": int(age)},
            )
        try:
            path.unlink()
        except OSError:
            pass
    try:
        fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        raise ArwError(
            "ARW_CONFLICT",
            f"项目正在执行「{job}」，请稍后再试",
            data={"job": job},
        ) from exc
    try:
        os.write(fd, payload.encode("utf-8"))
        os.close(fd)
        yield path
    finally:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass


__all__ = ["catalog_job_lock"]

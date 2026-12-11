"""
能力图叶盘写锁。

作用：同一 leaf 下 CFM JSON 互斥写入，防 K 路并行撕裂。
业务关联：缺口补跑批次 / 清单 / 结案 / 对齐结果。
上游：cfm_gap_run · cfm_gap_pool · Align 回写。
下游：atomic_write_json。
关联文档：browser-use缺口补跑三账号Worker池-平台落地方案 v1.1.1 §6.4。
"""

from __future__ import annotations

import os
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from adapters.browser_use.cfm_io import CFM_REL, ensure_cfm_dir
from adapters.browser_use.paths import normalize_leaf_dir

_LOCK_NAME = ".write.lock"
_DEFAULT_TIMEOUT_SEC = 60.0
_POLL_SEC = 0.05


@contextmanager
def leaf_cfm_write_lock(
    leaf_dir: str | Path,
    *,
    timeout_sec: float = _DEFAULT_TIMEOUT_SEC,
) -> Iterator[Path]:
    """
    功能：获取叶级 CFM 写锁（fcntl / 独占创建）。

    业务含义：锁文件位于 能力图/.write.lock；超时抛 TimeoutError。
    上游：finalize / 批次回写 / 结案。
    下游：调用方在 with 内完成全部相关 atomic_write。
    """
    leaf = normalize_leaf_dir(leaf_dir)
    root = ensure_cfm_dir(leaf)
    lock_path = root / _LOCK_NAME
    deadline = time.monotonic() + max(1.0, float(timeout_sec))
    fd: int | None = None
    while True:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
            os.write(fd, f"pid={os.getpid()} ts={time.time()}\n".encode("utf-8"))
            break
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise TimeoutError(f"叶盘写锁超时: {lock_path}") from None
            # 僵锁：持有者 pid 已死则清
            try:
                text = lock_path.read_text(encoding="utf-8", errors="ignore")
                pid_s = ""
                for part in text.split():
                    if part.startswith("pid="):
                        pid_s = part.split("=", 1)[1]
                if pid_s.isdigit():
                    try:
                        os.kill(int(pid_s), 0)
                    except ProcessLookupError:
                        try:
                            lock_path.unlink(missing_ok=True)
                        except OSError:
                            pass
                        continue
                    except OSError:
                        pass
            except OSError:
                pass
            time.sleep(_POLL_SEC)
        except OSError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(_POLL_SEC)
    try:
        yield lock_path
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        try:
            lock_path.unlink(missing_ok=True)
        except OSError:
            pass


def cfm_rel_root(leaf_dir: str | Path) -> Path:
    """功能：返回叶内能力图目录。"""
    leaf = normalize_leaf_dir(leaf_dir)
    return leaf / "browser_use" / "v1" / CFM_REL

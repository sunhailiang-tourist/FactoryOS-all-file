"""
BrowserExplore SessionBroker。

作用：CDP 独占锁 + 创建/回收 browser-use Browser（禁止无参 Cloud 默认）。
业务关联：探索 Job 与 REA 串行占 CDP。
上游：PhaseRunner。
下游：browser_use.Browser（可选依赖）。
关联文档：PLAT-BU-v1.0.2 §5 M2。
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

from adapters.browser_use.config import cdp_lock_path
from adapters.browser_use.errors import (
    EXPLORE_CDP_BUSY,
    ExploreError,
    INFRA_BROWSER_ATTACH_FAILED,
)


class CdpLease:
    """
    功能：基于文件的 CDP 租约。

    业务含义：同 CDP 第二 Job 拒绝（AC-BU-04c）。
    """

    def __init__(self, cdp_url: str, job_id: str) -> None:
        self.cdp_url = cdp_url
        self.job_id = job_id
        self.path = cdp_lock_path(cdp_url)
        self._held = False

    def _owner_still_holds(self, meta: dict[str, Any], *, stale_sec: float, now: float) -> bool:
        """
        功能：判断锁属主是否仍有效占用。

        业务含义：属主 Job 已终态 / worker pid 已死 / 超时 → 允许接管，避免僵尸锁卡死真机。
        """
        owner = str(meta.get("job_id") or "")
        if not owner or owner == self.job_id:
            return False
        ts = float(meta.get("acquired_at") or 0)
        if ts and (now - ts) >= stale_sec:
            return False
        pid = meta.get("pid")
        try:
            pid_i = int(pid) if pid is not None else None
        except (TypeError, ValueError):
            pid_i = None
        if pid_i:
            try:
                os.kill(pid_i, 0)
            except ProcessLookupError:
                return False
            except PermissionError:
                pass
            except OSError:
                return False
        # 对照 jobs 落盘：非 running 视为可抢
        try:
            from adapters.browser_use.config import jobs_dir

            jp = jobs_dir() / f"{owner}.json"
            if jp.is_file():
                job = json.loads(jp.read_text(encoding="utf-8"))
                if str(job.get("status") or "") != "running":
                    return False
                # running 但声明的 worker_pid 已死
                wpid = job.get("worker_pid")
                try:
                    wpid_i = int(wpid) if wpid is not None else None
                except (TypeError, ValueError):
                    wpid_i = None
                if wpid_i:
                    try:
                        os.kill(wpid_i, 0)
                    except ProcessLookupError:
                        return False
                    except OSError:
                        pass
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            pass
        return True

    def acquire(self, *, stale_sec: float = 7200.0) -> None:
        now = time.time()
        if self.path.is_file():
            try:
                meta = json.loads(self.path.read_text(encoding="utf-8"))
                if self._owner_still_holds(meta if isinstance(meta, dict) else {}, stale_sec=stale_sec, now=now):
                    owner = str(meta.get("job_id") or "")
                    raise ExploreError(
                        EXPLORE_CDP_BUSY,
                        f"CDP 被 job={owner} 占用",
                        data={"cdp_url": self.cdp_url, "owner_job_id": owner},
                    )
            except ExploreError:
                raise
            except (OSError, json.JSONDecodeError, TypeError, ValueError):
                pass
        self.path.write_text(
            json.dumps(
                {
                    "job_id": self.job_id,
                    "cdp_url": self.cdp_url,
                    "acquired_at": now,
                    "pid": os.getpid(),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        self._held = True

    def release(self) -> None:
        if not self._held:
            return
        try:
            if self.path.is_file():
                meta = json.loads(self.path.read_text(encoding="utf-8"))
                if str(meta.get("job_id") or "") in {"", self.job_id}:
                    self.path.unlink(missing_ok=True)
        except (OSError, json.JSONDecodeError, TypeError):
            try:
                self.path.unlink(missing_ok=True)
            except OSError:
                pass
        self._held = False


def build_browser(spec_browser: dict[str, Any]) -> Any:
    """
    功能：构造 browser-use Browser（仅 cdp_url 路径）。

    禁止：Browser() 无参云默认。
    """
    try:
        from browser_use import Browser  # type: ignore
    except ImportError as exc:
        raise ExploreError(
            INFRA_BROWSER_ATTACH_FAILED,
            "未安装 browser-use；请 pip install 'browser-use==1.0.2'",
            data={"detail": str(exc)},
        ) from exc

    cdp_url = str(spec_browser.get("cdp_url") or "").strip()
    if not cdp_url:
        raise ExploreError(INFRA_BROWSER_ATTACH_FAILED, "缺少 browser.cdp_url")
    kwargs: dict[str, Any] = {
        "cdp_url": cdp_url,
        "keep_alive": bool(spec_browser.get("keep_alive", True)),
    }
    domains = spec_browser.get("allowed_domains")
    if domains:
        kwargs["allowed_domains"] = list(domains)
    try:
        return Browser(**kwargs)
    except TypeError:
        raise ExploreError(
            INFRA_BROWSER_ATTACH_FAILED,
            "Browser(cdp_url=...) 构造失败（参数不兼容）",
            data={"kwargs_keys": list(kwargs.keys())},
        )
    except Exception as exc:  # noqa: BLE001
        raise ExploreError(
            INFRA_BROWSER_ATTACH_FAILED,
            f"Browser 附着失败: {exc}",
            data={"cdp_url": cdp_url},
        ) from exc


async def stop_browser(browser: Any) -> None:
    """功能：停止 keep_alive 浏览器。"""
    if browser is None:
        return
    stop = getattr(browser, "stop", None)
    if stop is None:
        return
    try:
        await stop()
    except Exception:  # noqa: BLE001
        pass

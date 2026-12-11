"""
CodingAgentPort — Cursor 模式 A。

作用：plan → agent_plan.md；implement → IMPLEMENT.md + agent_job.json；
完成靠 agent-complete。禁止伪装一键 run。
关联：Cursor编码协议.md · S5。
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.platform.errors import ArwError
from app.platform.workspace import pool_dir


def plan(
    *,
    job_id: str,
    capability: dict[str, Any],
    evidence_summary: str,
) -> dict[str, Any]:
    cid = capability["capability_id"]
    ver = capability["version"]
    root = pool_dir(cid, ver)
    (root / "capability.json").write_text(
        json.dumps(capability, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    plan_md = root / "agent_plan.md"
    plan_md.write_text(
        f"""# Agent Plan — {cid} v{ver}

## 目标
{capability.get("business_verb")}

## 证据摘要
{evidence_summary}

## 实现约束
- 只读；经 DbReadonlyPort / Guard
- 对照 eval_suite_ref={capability.get("eval_suite_ref")}
- 输出写入 `code/`，测试写入 `tests/`

## 步骤
1. 阅读 capability.json
2. 实现 lookup
3. 跑 tests
""",
        encoding="utf-8",
    )
    job = {
        "job_id": job_id,
        "capability_id": cid,
        "version": ver,
        "stage": "plan",
        "status": "queued",
        "adapter": "cursor",
        "idempotency_key": f"{job_id}:plan",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "error_code": None,
        "artifact_ref": str(root),
    }
    (root / "agent_job.json").write_text(
        json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return job


def implement(*, job_id: str, capability: dict[str, Any]) -> dict[str, Any]:
    cid = capability["capability_id"]
    ver = capability["version"]
    root = pool_dir(cid, ver)
    job_path = root / "agent_job.json"
    if not job_path.is_file():
        raise ArwError("ARW_CONFLICT", "缺少 agent_job.json，须先 plan")
    job = json.loads(job_path.read_text(encoding="utf-8"))
    if job.get("status") == "succeeded" and job.get("stage") == "implement":
        raise ArwError("ARW_CONFLICT", "implement 已成功，同键禁止重提")
    (root / "IMPLEMENT.md").write_text(
        f"""# IMPLEMENT — Cursor 模式 A

请在本 workspace 实现 `{cid}`：

1. 代码写入 `code/`
2. 测试写入 `tests/`
3. 完成后调用 `POST /api/v1/jobs/{job_id}/agent-complete`

对照：`eval_suite_ref={capability.get("eval_suite_ref")}`
""",
        encoding="utf-8",
    )
    (root / "code").mkdir(exist_ok=True)
    (root / "tests").mkdir(exist_ok=True)
    job.update(
        {
            "stage": "implement",
            "status": "running",
            "idempotency_key": f"{job_id}:implement",
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "artifact_ref": str(root / "code"),
        }
    )
    job_path.write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")
    return job


def complete(
    *,
    job_id: str,
    capability_id: str,
    version: str,
    test_exit_code: int,
    logs_ref: str | None = None,
) -> dict[str, Any]:
    root = pool_dir(capability_id, version)
    job_path = root / "agent_job.json"
    if not job_path.is_file():
        raise ArwError("ARW_NOT_FOUND", "agent_job.json 缺失")
    job = json.loads(job_path.read_text(encoding="utf-8"))
    if job.get("status") == "succeeded":
        raise ArwError("ARW_CONFLICT", "已成功完成，禁止重复 complete")
    if test_exit_code != 0:
        job["status"] = "failed"
        job["error_code"] = "ARW_AGENT_FAILED"
        job_path.write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")
        raise ArwError("ARW_AGENT_FAILED", f"测试退出码 {test_exit_code}", data={"logs_ref": logs_ref})
    job["status"] = "succeeded"
    job["error_code"] = None
    job["updated_at"] = datetime.now(timezone.utc).isoformat()
    job_path.write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")
    return job


def read_job(capability_id: str, version: str) -> dict[str, Any]:
    p = pool_dir(capability_id, version) / "agent_job.json"
    if not p.is_file():
        raise ArwError("ARW_NOT_FOUND", "agent_job 不存在")
    return json.loads(p.read_text(encoding="utf-8"))

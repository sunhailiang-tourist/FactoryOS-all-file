"""
BrowserExplore PhaseRunner。

作用：分阶段 Agent 任务（enter→enumerate→crud）；映射官方 status/success。
业务关联：自主摸路全链路；允许增删改查。
上游：Port。
下游：browser-use Agent · TraceWriter。
关联文档：PLAT-BU-v1.0.2 §5 M3 · §3 结果语义。
"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from typing import Any, Callable

from adapters.browser_use.errors import (
    EXPLORE_AGENT_FAILED,
    EXPLORE_BUDGET_EXHAUSTED,
    EXPLORE_CANCELLED,
    EXPLORE_NO_CONTROLS,
    ExploreError,
    INFRA_BROWSER_ATTACH_FAILED,
)
from adapters.browser_use.schemas import AgentExploreSubset
from adapters.browser_use.session_broker import CdpLease, build_browser, stop_browser
from adapters.browser_use.trace_writer import assemble_trace, write_trace
from adapters.browser_use.transfer_staging import stage_handoff


def _phase_task(
    phase: str,
    *,
    allow_mutations: bool,
    hints: list[str],
    start_url: str | None,
    username: str | None = None,
    password: str | None = None,
) -> str:
    hint_txt = "\n".join(f"- {h}" for h in hints) if hints else "- （无额外 hints）"
    start = f"先打开或确认页面：{start_url}\n" if start_url else "在当前已打开的业务页上操作。\n"
    login = ""
    if username:
        # 业务含义：Agent 无法执行 Python os.environ；必须把可键入的密码写入任务，
        # 否则会话掉线回到登录页时只会弹「请输入密码」。轨迹/日志仍禁止复述。
        if password:
            login = (
                f"若出现登录页：用户名填「{username}」，密码填「{password}」后点击登录。\n"
                "禁止在 steps/note/最终答案/截图说明中复述或打印密码明文。\n"
                "不要猜测其它地址或账号。\n"
            )
        else:
            login = (
                f"若出现登录页：用户名填「{username}」。\n"
                "当前环境未提供密码，无法自动登录；不要空点登录。\n"
            )
    mut = "允许增删改查（create/update/delete/read）；不要自我限制为只读。\n" if allow_mutations else "本轮只读。\n"
    common = (
        f"{start}{login}{mut}"
        "先用 bu.state()/可访问性树枚举可见控件，必要时用 js/cdp 深挖。\n"
        f"上下文 hints:\n{hint_txt}\n"
        "最终用结构化输出返回 controls_found 与 steps（含 locator/action/intent/ok/url_after）。\n"
    )
    if phase == "enter":
        return common + "本阶段目标：打开入口、完成登录（如需）、进入或确认目标业务页，记录 navigate/enter/login 步骤。"
    if phase == "enumerate":
        return common + "本阶段目标：枚举主要可交互控件到 controls_found；可点查看类按钮。"
    return (
        common
        + "本阶段目标：尽量覆盖不少于两类 intent（含读与写）；"
        "对可见的新增/编辑/删除/查询等操作做真实尝试并记录结果。"
    )


def map_agent_result(result: Any) -> tuple[str, str | None, bool | None]:
    """
    功能：官方 result.status/success → 平台 status / error_code / success。

    依据：docs Output（completed|max_steps|timeout|error）。
    """
    status = str(getattr(result, "status", "") or "")
    success = getattr(result, "success", None)
    if status in {"max_steps", "timeout"}:
        return "failed", EXPLORE_BUDGET_EXHAUSTED, False if success is None else bool(success)
    if status == "error":
        return "failed", EXPLORE_AGENT_FAILED, False
    if status == "completed":
        if success is False:
            return "completed", EXPLORE_AGENT_FAILED, False
        if success is True:
            return "completed", None, True
        # success is None：完成但无自评 → 不标业务全成功
        return "completed", None, None
    return "failed", EXPLORE_AGENT_FAILED, False


def _is_llm_rate_limited(text: str | None) -> bool:
    """功能：判断是否大模型限流（429 / 使用上限等）。"""
    raw = str(text or "")
    low = raw.lower()
    return (
        "modelratelimiterror" in low
        or "status_code: 429" in low
        or "rate limit" in low
        or "ratelimit" in low
        or "使用上限" in raw
        or "1308" in raw
    )


def _build_llm(llm_cfg: dict[str, Any], *, api_key: str | None = None) -> Any:
    """
    功能：构造 browser-use ChatOpenAI（与 Cursor BYOK 共用同一套 key/base_url）。

    业务含义：provider=cursor|openai|openai_compatible 均走 OpenAI 兼容 HTTP；
    api_key 可显式传入以便限流后切换备选 Key。
    """
    from browser_use import ChatOpenAI  # type: ignore

    model = str(llm_cfg.get("model") or "").strip()
    api_key_env = str(llm_cfg.get("api_key_env") or "OPENAI_API_KEY")
    key = (
        (api_key or "").strip()
        or str(llm_cfg.get("api_key") or os.environ.get(api_key_env) or "").strip()
    )
    base_url = llm_cfg.get("base_url")
    kwargs: dict[str, Any] = {"api_key": key}
    if base_url:
        kwargs["base_url"] = str(base_url)
    return ChatOpenAI(model, **kwargs)


async def _run_phases_async(
    *,
    job_id: str,
    spec: dict[str, Any],
    leaf_dir: Path,
    cancel_check: Callable[[], bool] | None = None,
) -> dict[str, Any]:
    browser_cfg = dict(spec.get("browser") or {})
    target = dict(spec.get("target") or {})
    policy = dict(spec.get("policy") or {})
    domains = list(target.get("allowed_domains") or [])
    if domains:
        browser_cfg["allowed_domains"] = domains

    lease = CdpLease(str(browser_cfg.get("cdp_url") or ""), job_id)
    lease.acquire()
    browser = None
    phases_out: list[dict[str, Any]] = []
    controls: list[dict[str, Any]] = []
    steps: list[dict[str, Any]] = []
    workspace_ref: str | None = None
    cost_usd = None
    final_status = "failed"
    error_code: str | None = EXPLORE_AGENT_FAILED
    success: bool | None = False
    note = ""

    try:
        if cancel_check and cancel_check():
            raise ExploreError(EXPLORE_CANCELLED, "job cancelled before browser")

        browser = build_browser(browser_cfg)
        try:
            from browser_use import Agent  # type: ignore
        except ImportError as exc:
            raise ExploreError(
                INFRA_BROWSER_ATTACH_FAILED,
                "未安装 browser-use==1.0.2",
                data={"detail": str(exc)},
            ) from exc

        from adapters.browser_use.config import llm_api_key_pool

        llm_cfg = dict(spec.get("llm") or {})
        key_pool = llm_api_key_pool()
        if not key_pool and llm_cfg.get("api_key"):
            key_pool = [str(llm_cfg.get("api_key"))]
        key_idx = 0
        active_key = key_pool[key_idx] if key_pool else ""
        llm = _build_llm(llm_cfg, api_key=active_key or None)
        key_switches = 0
        reasoning = str(llm_cfg.get("reasoning") or "high")
        max_steps = int(policy.get("max_steps") or 120)
        timeout_sec = int(policy.get("timeout_sec") or 2400)
        allow_mut = bool(policy.get("allow_mutations", True))
        hints = [str(x) for x in (target.get("hints") or [])]
        start_url = target.get("start_url")
        cred = dict(target.get("credentials") or {})
        username = str(cred.get("username") or "").strip() or None
        password = str(cred.get("password") or "").strip() or None
        # Job JSON 经 strip_secrets 落盘后无密码；worker 侧从环境变量回填（串行 .env / 池槽私有 env）
        if not password:
            password = (
                os.environ.get("JINDIE_PASSWORD")
                or os.environ.get("ARW_WEB_PASSWORD")
                or os.environ.get("TARGET_PASSWORD")
                or ""
            ).strip() or None
        if not username:
            username = (
                os.environ.get("JINDIE_USERNAME")
                or os.environ.get("ARW_WEB_USER")
                or os.environ.get("TARGET_USERNAME")
                or ""
            ).strip() or None
        phase_names = [str(p) for p in (policy.get("phases") or ["enter", "enumerate", "crud"])]
        # GLM 等兼容端点无 reasoning 参数，避免无意义告警
        if str(llm_cfg.get("model") or "").lower().startswith("glm"):
            reasoning = None  # type: ignore[assignment]

        agent = None
        for idx, phase in enumerate(phase_names):
            if cancel_check and cancel_check():
                raise ExploreError(EXPLORE_CANCELLED, f"cancelled at phase={phase}")
            task = _phase_task(
                phase,
                allow_mutations=allow_mut,
                hints=hints,
                start_url=str(start_url) if start_url else None,
                username=username,
                password=password,
            )
            # 单 phase：限流则切备选 Key 重试（可扩展多把）
            while True:
                if agent is None:
                    agent_kwargs: dict[str, Any] = {
                        "llm": llm,
                        "browser": browser,
                        "mode": "ultrafast",
                        "output_model_schema": AgentExploreSubset,
                        "workspace": str(leaf_dir / "browser_use" / "v1" / "workspace"),
                    }
                    if reasoning:
                        agent_kwargs["reasoning"] = reasoning
                    agent = Agent(task, **agent_kwargs)
                else:
                    agent.add_new_task(task)
                result = None
                run_err: str | None = None
                try:
                    result = await agent.run(max_steps=max_steps, timeout=timeout_sec)
                except Exception as run_exc:  # noqa: BLE001
                    run_err = f"{type(run_exc).__name__}: {run_exc}"
                    if _is_llm_rate_limited(run_err) and key_idx + 1 < len(key_pool):
                        key_idx += 1
                        active_key = key_pool[key_idx]
                        os.environ["OPENAI_API_KEY"] = active_key
                        llm = _build_llm(llm_cfg, api_key=active_key)
                        agent = None
                        key_switches += 1
                        continue
                    final_status = "failed"
                    error_code = EXPLORE_AGENT_FAILED
                    success = False
                    note = run_err
                    phases_out.append(
                        {"name": phase, "ok": False, "agent_status": "failed"}
                    )
                    break

                st, err, suc = map_agent_result(result)
                fail_note = str(getattr(result, "error", "") or run_err or "")
                if (
                    st != "completed"
                    and _is_llm_rate_limited(fail_note)
                    and key_idx + 1 < len(key_pool)
                ):
                    key_idx += 1
                    active_key = key_pool[key_idx]
                    os.environ["OPENAI_API_KEY"] = active_key
                    llm = _build_llm(llm_cfg, api_key=active_key)
                    agent = None
                    key_switches += 1
                    continue

                subset = getattr(result, "structured_output", None)
                phase_controls: list[dict[str, Any]] = []
                phase_steps: list[dict[str, Any]] = []
                if subset is not None:
                    raw = subset.model_dump() if hasattr(subset, "model_dump") else dict(subset)
                    phase_controls = list(raw.get("controls_found") or [])
                    phase_steps = list(raw.get("steps") or [])
                    for s in phase_steps:
                        if not s.get("phase"):
                            s["phase"] = phase
                controls = phase_controls or controls
                steps.extend(phase_steps)
                phases_out.append(
                    {
                        "name": phase,
                        "ok": st == "completed" and suc is not False,
                        "agent_status": st,
                    }
                )
                cost_usd = getattr(result, "cost_usd", None)
                workspace_ref = str(getattr(agent, "workspace", "") or workspace_ref or "")
                final_status = st if st != "completed" else final_status
                if st == "completed":
                    final_status = "completed"
                    error_code = err
                    success = suc
                    if suc is False:
                        # 本 phase 完成但业务 success=false：停更诚实
                        break
                else:
                    final_status = "failed"
                    error_code = err or EXPLORE_AGENT_FAILED
                    success = False
                    note = fail_note
                    if key_switches:
                        note = f"{note}（已切换备用 Key {key_switches} 次仍失败）"
                break

            if final_status != "completed" or success is False:
                break
            _ = idx

        if final_status == "completed" and not controls and not any(
            s.get("intent") == "enumerate" for s in steps
        ):
            # 枚举空：诚实码（不覆盖已有失败）
            if not steps:
                error_code = EXPLORE_NO_CONTROLS
                final_status = "failed"
                success = False

        if final_status == "infra_unavailable":
            pass
        elif final_status == "failed" and error_code in {
            INFRA_BROWSER_ATTACH_FAILED,
        }:
            final_status = "infra_unavailable"

        trace = assemble_trace(
            job_id=job_id,
            leaf_ref=dict(spec.get("leaf_ref") or {}),
            status=final_status if final_status != "infra_unavailable" else "infra_unavailable",
            error_code=error_code,
            browser={"cdp_url": browser_cfg.get("cdp_url"), "attached": True},
            phases=phases_out,
            controls_found=controls,
            steps=steps,
            workspace_ref=workspace_ref,
            metrics={
                "steps_total": len(steps),
                "mutations": sum(1 for s in steps if s.get("intent") in {"create", "update", "delete"}),
                "cost_usd": cost_usd,
            },
            success=success,
            note=note,
        )
        # 落盘前脱敏（密钥红线）
        from adapters.browser_use.explore_brief import strip_secrets
        from adapters.browser_use.prior_compare import write_prior_compare

        trace = strip_secrets(trace)
        write_trace(leaf_dir, trace)
        if final_status == "completed":
            write_prior_compare(
                leaf_dir,
                trace=trace,
                expect_intents=list(spec.get("expect_intents") or []),
                expect_controls=list(spec.get("expect_controls") or []),
            )
            # CFM Align：强制缺口清单；失败不改 trace.success
            try:
                from adapters.browser_use.cfm_pipeline import run_cfm_after_explore

                run_cfm_after_explore(
                    leaf_dir,
                    trace=trace,
                    expect_intents=list(spec.get("expect_intents") or []),
                    expect_controls=list(spec.get("expect_controls") or []),
                )
            except Exception:
                pass
        stage_handoff(leaf_dir)
        return trace
    except ExploreError as exc:
        status = "infra_unavailable" if exc.code.startswith("infra_") or exc.code == "llm_unavailable" else "failed"
        if exc.code == EXPLORE_CANCELLED:
            status = "cancelled"
        trace = assemble_trace(
            job_id=job_id,
            leaf_ref=dict(spec.get("leaf_ref") or {}),
            status=status,
            error_code=exc.code,
            browser={"cdp_url": browser_cfg.get("cdp_url"), "attached": False},
            phases=phases_out,
            controls_found=controls,
            steps=steps,
            workspace_ref=workspace_ref,
            success=False,
            note=exc.message,
        )
        from adapters.browser_use.explore_brief import strip_secrets

        trace = strip_secrets(trace)
        write_trace(leaf_dir, trace)
        stage_handoff(leaf_dir)
        return trace
    finally:
        try:
            await stop_browser(browser)
        finally:
            lease.release()


def run_explore(
    *,
    job_id: str,
    spec: dict[str, Any],
    leaf_dir: Path,
    cancel_check: Callable[[], bool] | None = None,
) -> dict[str, Any]:
    """
    功能：同步入口（内部 asyncio.run）。

    上游：Port 后台线程。
    业务含义：CDP 锁在 asyncio 内 finally 释放后，才允许推进一键补跑下一条。
    """
    trace = asyncio.run(
        _run_phases_async(job_id=job_id, spec=spec, leaf_dir=leaf_dir, cancel_check=cancel_check)
    )
    # 锁已释放：推进缺口补跑批次（无运行批次则立即返回；失败不拦）
    try:
        from app.features.browser_explore.service import continue_cfm_gap_batch_after_job

        continue_cfm_gap_batch_after_job(
            leaf_dir, finished_job_id=job_id, trace=trace if isinstance(trace, dict) else {}
        )
    except Exception:
        pass
    return trace

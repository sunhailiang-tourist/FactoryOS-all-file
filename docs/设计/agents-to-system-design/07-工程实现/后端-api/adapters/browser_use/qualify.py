"""
合格 L1 复合判定（Q1–Q6）。

作用：生产逆前门禁唯一谓词；禁止只用 business_full_success 冒充。
业务关联：FD-BU-UPSTREAM M-Gate · 策略 §0.3。
上游：gate API · start_leaf_reverse · 工作台继续逆向。
下游：GateResult JSON。
关联文档：browser-use上游打通 FD-v1.0.2 §6。
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from adapters.browser_use.config import jobs_dir
from adapters.browser_use.paths import normalize_leaf_dir
from adapters.browser_use.schemas import business_full_success, validate_explore_trace

REQUIRED_PHASES = ("enter", "enumerate", "crud")
REQUIRED_INTENTS = ("read", "create", "update", "delete")
EXPLORE_TRACE_REL = "browser_use/v1/explore_trace.json"
HANDOFF_REL = "browser_use/v1/rea_transfer/handoff.json"
PRIOR_COMPARE_REL = "browser_use/v1/prior_compare.json"


def normalize_step_intent(intent: str | None) -> str:
    """
    功能：将 Agent 自由文本 intent 归一到 Q6 四枚举。

    业务含义：真机 Agent 常写「写-create：…」「编辑…改为…」；
    门禁只认 read|create|update|delete。归一化不发明成功，只映射已有语义。
    上游：qualify Q6 · prior_compare · CFM Align · 摘要 API。
    下游：GateResult / 对比 found 集合。
    """
    raw = str(intent or "").strip()
    if not raw:
        return ""
    low = raw.lower()
    if low in REQUIRED_INTENTS:
        return low
    # 写路径优先：写-create / 写-update / 写-delete（含英文单词夹在中文里）
    if "写-create" in low or low.startswith("create") or (
        "create" in low and ("写" in raw or "新建" in raw or "新增" in raw)
    ):
        return "create"
    if "写-update" in low or (
        "update" in low and ("写" in raw or "修改" in raw or "更新" in raw or "编辑" in raw)
    ):
        return "update"
    if "写-delete" in low or (
        "delete" in low and ("写" in raw or "删除" in raw)
    ):
        return "delete"
    # 读路径：读-* / 查询 / 查看 / read
    if (
        raw.startswith("读-")
        or low.startswith("read")
        or "查询" in raw
        or "查看" in raw
        or "read" in low
    ):
        return "read"
    if "新建" in raw or "新增" in raw:
        return "create"
    # 与 Brief crud_map / FD-BU-CFM WP0.5 对齐：编辑|改为|改成|变更 → update
    if "修改" in raw or "更新" in raw or "编辑" in raw or "改为" in raw or "改成" in raw or "变更" in raw:
        return "update"
    if "删除" in raw:
        return "delete"
    # 「保存」粗映射 create（与 Brief 一致；细能力仍靠 capability_id）
    if "保存" in raw:
        return "create"
    return low


def resolve_step_crud_intent(step: dict[str, Any] | None) -> str:
    """
    功能：从 step.intent 归一；失败则回退 step.phase∈CRUD。

    业务含义：消「编辑…改为…」文案未归一但 phase=update 的 Q6/Align 误杀（AC-CFM-15）。
    上游：qualify Q6 · CFM Observe/Align · prior_compare。
    下游：read|create|update|delete|""|其他原文小写。
    """
    if not isinstance(step, dict):
        return ""
    n = normalize_step_intent(str(step.get("intent") or ""))
    if n in REQUIRED_INTENTS:
        return n
    phase = str(step.get("phase") or "").strip().lower()
    if phase in REQUIRED_INTENTS:
        return phase
    return n


def _load_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return raw if isinstance(raw, dict) else None


def _q5_real_machine(trace: dict[str, Any], *, allow_fixture: bool) -> tuple[bool, str | None]:
    """
    功能：Q5 真机判定。

    业务含义：生产拒夹具；单测可 allow_fixture。
    """
    browser = trace.get("browser") if isinstance(trace.get("browser"), dict) else {}
    if browser.get("attached") is not True:
        return False, "Q5_browser_not_attached"
    if allow_fixture:
        return True, None
    if trace.get("fixture") is True or str(trace.get("source") or "").lower() == "fixture":
        return False, "Q5_fixture_trace"
    job_id = str(trace.get("job_id") or "").strip()
    if not job_id:
        return False, "Q5_missing_job_id"
    job = _load_json(jobs_dir() / f"{job_id}.json")
    if not job:
        return False, "Q5_job_meta_missing"
    if job.get("fixture") is True or str(job.get("source") or "").lower() == "fixture":
        return False, "Q5_fixture_job"
    return True, None


def qualify_trace(
    trace: dict[str, Any] | None,
    *,
    trace_exists: bool,
    allow_fixture: bool = False,
) -> dict[str, Any]:
    """
    功能：对已加载 trace 做 Q1–Q6（Q1 由 trace_exists 表达）。

    返回：GateResult 字典。
    """
    reasons: list[str] = []
    q_bits = {f"Q{i}": False for i in range(1, 7)}

    q_bits["Q1"] = bool(trace_exists)
    if not q_bits["Q1"]:
        reasons.append("Q1_missing_explore_trace")

    if not isinstance(trace, dict):
        reasons.append("Q2_trace_not_object")
        return _gate_result(False, reasons, q_bits)

    v_errs = validate_explore_trace(trace)
    phases = trace.get("phases")
    phases_ok_shape = isinstance(phases, list) and len(phases) > 0
    if str(trace.get("status") or "") == "completed" and not phases_ok_shape:
        v_errs = list(v_errs) + ["phases_required_when_completed"]
    q_bits["Q2"] = len(v_errs) == 0 and phases_ok_shape
    if not q_bits["Q2"]:
        reasons.extend([f"Q2_{e}" for e in (v_errs or ["phases_missing"])])

    q_bits["Q3"] = business_full_success(trace)
    if not q_bits["Q3"]:
        reasons.append("Q3_not_business_full_success")

    by_name: dict[str, dict[str, Any]] = {}
    if isinstance(phases, list):
        for p in phases:
            if isinstance(p, dict) and p.get("name"):
                by_name[str(p["name"])] = p
    q4 = True
    for name in REQUIRED_PHASES:
        p = by_name.get(name) or {}
        if p.get("ok") is not True or str(p.get("agent_status") or "") != "completed":
            q4 = False
            reasons.append(f"Q4_phase_incomplete:{name}")
    q_bits["Q4"] = q4 and all(n in by_name for n in REQUIRED_PHASES)

    ok5, r5 = _q5_real_machine(trace, allow_fixture=allow_fixture)
    q_bits["Q5"] = ok5
    if r5:
        reasons.append(r5)

    steps = trace.get("steps") if isinstance(trace.get("steps"), list) else []
    missing_intents: list[str] = []
    for intent in REQUIRED_INTENTS:
        hit = any(
            isinstance(s, dict)
            and resolve_step_crud_intent(s) == intent
            and s.get("ok") is True
            for s in steps
        )
        if not hit:
            missing_intents.append(intent)
            reasons.append(f"Q6_missing_intent:{intent}")
    q_bits["Q6"] = len(missing_intents) == 0

    qualified = all(q_bits.values())
    return _gate_result(qualified, reasons, q_bits)


_INTENT_ZH = {
    "read": "查询",
    "create": "新建",
    "update": "修改",
    "delete": "删除",
}

_Q_BIT_ZH = {
    "Q1": "摸路轨迹文件",
    "Q2": "轨迹结构完整",
    "Q3": "业务全成功",
    "Q4": "三阶段完成",
    "Q5": "真机非夹具",
    "Q6": "增删改查齐全",
}


def humanize_gate_reason(code: str) -> str:
    """
    功能：把门禁机器码翻成中文要点（给人看，不给人啃代码）。

    上游：GateResult.reasons · 工作台黄框。
    """
    raw = str(code or "").strip()
    if not raw:
        return ""
    if raw.startswith("Q6_missing_intent:"):
        intent = raw.split(":", 1)[-1]
        return f"缺少成功的「{_INTENT_ZH.get(intent, intent)}」操作"
    if raw.startswith("Q4_phase_incomplete:"):
        phase = raw.split(":", 1)[-1]
        phase_zh = {"enter": "进入/登录", "enumerate": "枚举控件", "crud": "增删改查"}.get(
            phase, phase
        )
        return f"「{phase_zh}」阶段未完成"
    mapping = {
        "Q1_missing_explore_trace": "尚未落盘摸路轨迹",
        "Q2_trace_not_object": "轨迹不是合法对象",
        "Q3_not_business_full_success": "业务未全成功（success≠true 或未 completed）",
        "Q5_browser_not_attached": "浏览器未附着（非真机）",
        "Q5_fixture_trace": "轨迹标记为夹具，生产禁止",
        "Q5_missing_job_id": "轨迹缺少 job_id",
        "Q5_job_meta_missing": "找不到对应摸路任务元数据",
        "Q5_fixture_job": "任务元数据为夹具，生产禁止",
    }
    if raw in mapping:
        return mapping[raw]
    if raw.startswith("Q2_"):
        return f"轨迹校验未过：{raw[3:]}"
    return raw


def _gate_result(qualified: bool, reasons: list[str], q_bits: dict[str, bool]) -> dict[str, Any]:
    reasons_list = list(reasons)
    return {
        "schema_version": "bu.l1_gate.v1",
        "qualified": bool(qualified),
        "reasons": reasons_list,
        "reasons_zh": [humanize_gate_reason(r) for r in reasons_list],
        "q_bits": dict(q_bits),
        "q_bits_zh": {
            k: {"ok": bool(v), "label": _Q_BIT_ZH.get(k, k)} for k, v in q_bits.items()
        },
        "explore_trace_ref": EXPLORE_TRACE_REL,
        "handoff_ref": HANDOFF_REL,
        "prior_compare_ref": PRIOR_COMPARE_REL,
        "redirect": "browser_explore_workbench",
    }


def qualify_leaf_l1(
    leaf_dir: str | Path,
    *,
    allow_fixture: bool | None = None,
) -> dict[str, Any]:
    """
    功能：叶盘合格 L1 判定。

    业务含义：生产门禁入口；allow_fixture 默认跟随 ARW_BU_GATE_ALLOW_FIXTURE（测试用）。
    """
    if allow_fixture is None:
        allow_fixture = (os.environ.get("ARW_BU_GATE_ALLOW_FIXTURE") or "").strip() in {
            "1",
            "true",
            "TRUE",
            "yes",
        }
    leaf = normalize_leaf_dir(leaf_dir)
    trace_path = leaf / EXPLORE_TRACE_REL
    exists = trace_path.is_file()
    trace = _load_json(trace_path) if exists else None
    result = qualify_trace(trace, trace_exists=exists, allow_fixture=bool(allow_fixture))
    # 相对路径存在性补充
    if (leaf / PRIOR_COMPARE_REL).is_file():
        result["prior_compare_ref"] = PRIOR_COMPARE_REL
    else:
        result["prior_compare_ref"] = None
    if not (leaf / HANDOFF_REL).is_file():
        result["handoff_ref"] = None
    return result

"""
CFM 契约枚举与轻量校验（WP0）。

作用：假说能力图产物 schema_version / 枚举 / 建议层 enrichment 机检。
业务关联：FD-BU-CFM §6 · PLAT-BU-CFM-v1.1.0。
上游：Compile / Enrich / Align / RefPack。
下游：叶盘 browser_use/v1/cfm/* JSON。
关联文档：browser-use叶级假说能力图与缺口补跑-功能开发技术文档-FD-v1.0-2026-11-13.md。
"""

from __future__ import annotations

from typing import Any

SCHEMA_PRIOR_MAP = "arw.cfm.prior_map.v1"
SCHEMA_AI_SUGGESTIONS = "arw.cfm.ai_suggestions.v1"
SCHEMA_EXPLORE_REFERENCE = "arw.cfm.explore_reference.v1"
SCHEMA_OBSERVED_MAP = "arw.cfm.observed_map.v1"
SCHEMA_FUNCTION_MAP = "arw.cfm.function_map.v1"
SCHEMA_GAP_SET = "arw.cfm.gap_set.v1"

ORIGINS = frozenset({"from_prior", "ai_suggested"})
ROLES = frozenset({"main_chain", "side_op", "hint_only"})
SCOPES = frozenset({"leaf_business", "infra_or_noise"})
PRIORITIES = frozenset({"required", "optional"})
EVIDENCES = frozenset(
    {
        "absent",
        "hypothesized",
        "seen",
        "attempted",
        "verified_ok",
        "verified_fail",
        "conflict",
        "prior_unconfirmed",
    }
)
ALIGN_RESULTS = frozenset(
    {"sync", "prior_only", "suggest_only", "observed_only", "conflict"}
)
COMPILE_STATUSES = frozenset({"empty", "partial", "full"})
SCHEDULE_STATES = frozenset(
    {"open", "scheduled", "running", "done", "skipped", "blocked"}
)

# 参考包禁止逐步剧本键（AC-CFM-07）
FORBIDDEN_REF_KEYS = frozenset(
    {"click_sequence", "forced_steps", "playbook", "step_script"}
)


def enrichment_errors(node: dict[str, Any]) -> list[str]:
    """
    功能：校验 ai_suggested 节点 enrichment 四要素。

    业务含义：无出处提案禁止入库（AC-CFM-04/05）。
    上游：cfm_enrich 机检。
    下游：丢弃计数 / 接受列表。
    """
    errs: list[str] = []
    en = node.get("enrichment")
    if not isinstance(en, dict):
        return ["enrichment_missing"]
    for key in ("gap_reason", "rationale", "confidence"):
        if not str(en.get(key) or "").strip():
            errs.append(f"enrichment_{key}_empty")
    based = en.get("based_on")
    if not isinstance(based, list) or not based:
        errs.append("enrichment_based_on_empty")
    else:
        ok_one = False
        for b in based:
            if not isinstance(b, dict):
                continue
            if str(b.get("rel_path") or "").strip() and str(b.get("quote_span") or "").strip():
                ok_one = True
                break
        if not ok_one:
            errs.append("enrichment_based_on_no_quote")
    return errs


def explore_reference_forbidden_keys(doc: dict[str, Any]) -> list[str]:
    """
    功能：扫描参考包是否含逐步剧本禁止键。

    业务含义：先验不得变缰绳（AC-CFM-07）。
    """
    found: list[str] = []

    def walk(obj: Any) -> None:
        if isinstance(obj, dict):
            for k, v in obj.items():
                if str(k) in FORBIDDEN_REF_KEYS:
                    found.append(str(k))
                walk(v)
        elif isinstance(obj, list):
            for x in obj:
                walk(x)

    walk(doc)
    return sorted(set(found))


def validate_capability_node(
    node: dict[str, Any],
    *,
    require_enrichment: bool = False,
) -> list[str]:
    """
    功能：校验能力节点骨架字段。

    参数 require_enrichment：建议层必须带 enrichment。
    """
    errs: list[str] = []
    if not isinstance(node, dict):
        return ["node_not_object"]
    if not str(node.get("capability_id") or "").strip():
        errs.append("capability_id_empty")
    origin = str(node.get("origin") or "").strip()
    if origin not in ORIGINS:
        errs.append("origin_invalid")
    if str(node.get("role_in_flow") or "") not in ROLES:
        errs.append("role_in_flow_invalid")
    if str(node.get("scope") or "") not in SCOPES:
        errs.append("scope_invalid")
    pri = str(node.get("priority") or "optional")
    if pri not in PRIORITIES:
        errs.append("priority_invalid")
    if origin == "from_prior":
        sources = node.get("sources")
        if not isinstance(sources, list) or not sources:
            errs.append("from_prior_sources_empty")
    if require_enrichment or origin == "ai_suggested":
        errs.extend(enrichment_errors(node))
        if not str(node.get("display") or "").strip():
            errs.append("ai_display_empty")
    return errs

"""
CFM-Enrich：AI 建议层 + 机检（WP2）。

作用：对照说明类文档对真实层查缺补漏；无出处丢弃；失败降级空建议。
业务关联：FD-BU-CFM §7.3。
上游：Compile 之后 / 摸路前。
下游：能力图/AI建议.json · 补足报告.json。
关联文档：browser-use叶级假说能力图与缺口补跑-功能开发技术文档-FD-v1.0-2026-11-13.md。
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from adapters.browser_use.cfm_io import (
    AI_SUGGESTIONS_NAME,
    ENRICH_REPORT_NAME,
    atomic_write_json,
    ensure_cfm_dir,
    load_prior_map,
)
from adapters.browser_use.cfm_schemas import SCHEMA_AI_SUGGESTIONS, validate_capability_node
from adapters.browser_use.config import (
    cfm_enrich_doc_chars,
    cfm_enrich_enabled,
    llm_env_config,
)
from adapters.browser_use.paths import normalize_leaf_dir

_DOC_GLOBS = (
    "注册文档.md",
    "README.md",
    "R1/notes.md",
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def list_enrich_docs(leaf_dir: Path) -> list[Path]:
    """功能：枚举叶内白名单说明类文件（存在才返回）。"""
    leaf = normalize_leaf_dir(leaf_dir)
    out: list[Path] = []
    for rel in _DOC_GLOBS:
        p = leaf / rel
        if p.is_file():
            out.append(p)
    # 先验下规则/补充类 md
    prior = leaf / "先验"
    if prior.is_dir():
        for p in prior.rglob("*.md"):
            name = p.name
            if "规则" in name or "补充" in name or name in {"注册文档.md", "README.md"}:
                out.append(p)
    # 去重
    seen: set[str] = set()
    uniq: list[Path] = []
    for p in out:
        key = str(p.resolve())
        if key not in seen:
            seen.add(key)
            uniq.append(p)
    return uniq


def _suggest_id(display: str, rel_path: str) -> str:
    h = hashlib.sha1(f"{display.strip().lower()}|{rel_path}".encode("utf-8")).hexdigest()[:16]
    return f"suggest:{h}"


def _machine_filter(
    proposals: list[dict[str, Any]],
    *,
    prior_ids: set[str],
) -> tuple[list[dict[str, Any]], int, int]:
    accepted: list[dict[str, Any]] = []
    drop_quote = 0
    drop_noise = 0
    for raw in proposals:
        if not isinstance(raw, dict):
            drop_noise += 1
            continue
        node = dict(raw)
        node["origin"] = "ai_suggested"
        node.setdefault("role_in_flow", "hint_only")
        node.setdefault("scope", "leaf_business")
        node.setdefault("priority", "optional")
        display = str(node.get("display") or "").strip()
        if not display:
            drop_noise += 1
            continue
        if not str(node.get("capability_id") or "").strip():
            based = (node.get("enrichment") or {}).get("based_on") or []
            rel = ""
            if based and isinstance(based[0], dict):
                rel = str(based[0].get("rel_path") or "")
            node["capability_id"] = _suggest_id(display, rel)
        # 与真实层同 id：不入库为新点（本版简化：丢弃冲突提案，避免改 sources）
        if node["capability_id"] in prior_ids:
            drop_noise += 1
            continue
        errs = validate_capability_node(node, require_enrichment=True)
        if any(e.startswith("enrichment_") for e in errs):
            drop_quote += 1
            continue
        if errs:
            drop_noise += 1
            continue
        accepted.append(node)
    return accepted, drop_quote, drop_noise


def _heuristic_from_docs(
    leaf: Path,
    prior_displays: set[str],
    budget: int,
) -> list[dict[str, Any]]:
    """
    功能：无 LLM 时的确定性查缺（文档字面出现、真实层 display 未覆盖）。

    业务含义：降级路径仍要求 based_on.quote；不发明无出处能力。
    """
    proposals: list[dict[str, Any]] = []
    # 常见能力动词（平台通用，非厂商专名）
    verbs = ("提交", "审核", "反审核", "暂存", "禁用", "分配", "查询", "删除", "保存", "新增", "修改")
    used = 0
    for doc in list_enrich_docs(leaf):
        try:
            text = doc.read_text(encoding="utf-8")
        except OSError:
            continue
        rel = str(doc.relative_to(leaf)).replace("\\", "/")
        for v in verbs:
            if v in prior_displays:
                continue
            idx = text.find(v)
            if idx < 0:
                continue
            start = max(0, idx - 8)
            end = min(len(text), idx + len(v) + 8)
            quote = text[start:end].replace("\n", " ").strip()
            if not quote:
                continue
            proposals.append(
                {
                    "capability_id": _suggest_id(v, rel),
                    "origin": "ai_suggested",
                    "display": v,
                    "role_in_flow": "hint_only",
                    "scope": "leaf_business",
                    "priority": "optional",
                    "enrichment": {
                        "gap_reason": "真实层未见该能力字面，说明文档出现",
                        "rationale": f"文档「{rel}」含「{v}」，高概率为本叶能力",
                        "confidence": "medium",
                        "based_on": [
                            {"rel_path": rel, "quote_span": quote[:120], "channel": "doc"}
                        ],
                    },
                }
            )
            used += 1
            if used >= 8:
                return proposals
    _ = budget
    return proposals


def _llm_proposals(prior_map: dict[str, Any], docs_blob: str) -> list[dict[str, Any]]:
    """功能：调用 OpenAI 兼容接口；失败返回 []。"""
    cfg = llm_env_config()
    api_key = cfg.get("api_key")
    base = str(cfg.get("base_url") or "").rstrip("/")
    model = str(cfg.get("model") or "").strip()
    if not api_key or not base or not model:
        return []
    caps = [
        {"capability_id": c.get("capability_id"), "display": c.get("display")}
        for c in (prior_map.get("capabilities") or [])
        if isinstance(c, dict)
    ]
    system = (
        "你是叶级能力图谱补足助手。只输出 JSON："
        '{"capabilities":[{"display":"","gap_reason":"","rationale":"","confidence":"high|medium|low",'
        '"based_on":[{"rel_path":"","quote_span":"","channel":"doc"}]}],'
        '"insufficiency_notes":[{"text":"","based_on":[]}]}。'
        "禁止无 quote_span 的提案；禁止编造路径；不要逐步点击剧本。"
    )
    user = json.dumps(
        {"prior_capabilities": caps[:80], "docs": docs_blob[: cfm_enrich_doc_chars()]},
        ensure_ascii=False,
    )
    try:
        import urllib.request

        body = json.dumps(
            {
                "model": model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "temperature": 0.2,
            },
            ensure_ascii=False,
        ).encode("utf-8")
        req = urllib.request.Request(
            f"{base}/chat/completions",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        content = (
            ((raw.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        )
        content = content.strip()
        if content.startswith("```"):
            content = re.sub(r"^```(?:json)?\s*", "", content)
            content = re.sub(r"\s*```$", "", content)
        data = json.loads(content)
        caps_out = data.get("capabilities") if isinstance(data, dict) else None
        if not isinstance(caps_out, list):
            return []
        proposals: list[dict[str, Any]] = []
        for c in caps_out:
            if not isinstance(c, dict):
                continue
            proposals.append(
                {
                    "display": c.get("display"),
                    "enrichment": {
                        "gap_reason": c.get("gap_reason"),
                        "rationale": c.get("rationale"),
                        "confidence": c.get("confidence") or "medium",
                        "based_on": c.get("based_on") or [],
                    },
                }
            )
        return proposals
    except Exception:
        return []


def enrich_cfm_suggestions(
    leaf_dir: str | Path,
    prior_map: dict[str, Any] | None = None,
    *,
    write: bool = True,
    precomputed: list[dict[str, Any]] | None = None,
    allow_llm: bool = True,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """
    功能：产出 AI 建议层；关开关或失败则空建议。

    参数 precomputed：单测注入；allow_llm：生产可调 LLM。
    """
    leaf = normalize_leaf_dir(leaf_dir)
    prior = prior_map or load_prior_map(leaf) or {
        "schema_version": "arw.cfm.prior_map.v1",
        "capabilities": [],
    }
    prior_ids = {
        str(c.get("capability_id"))
        for c in (prior.get("capabilities") or [])
        if isinstance(c, dict) and c.get("capability_id")
    }
    prior_displays = {
        str(c.get("display") or "").strip()
        for c in (prior.get("capabilities") or [])
        if isinstance(c, dict) and c.get("display")
    }

    if not cfm_enrich_enabled() and precomputed is None:
        suggestions = {
            "schema_version": SCHEMA_AI_SUGGESTIONS,
            "leaf_ref": dict(prior.get("leaf_ref") or {}),
            "capabilities": [],
            "insufficiency_notes": [],
            "generated_at": _now(),
        }
        report = {
            "schema_version": "arw.cfm.enrich_report.v1",
            "status": "skipped",
            "dropped_no_quote": 0,
            "dropped_noise": 0,
            "accepted": 0,
            "generated_at": _now(),
        }
        if write:
            d = ensure_cfm_dir(leaf)
            atomic_write_json(d / AI_SUGGESTIONS_NAME, suggestions)
            atomic_write_json(d / ENRICH_REPORT_NAME, report)
        return suggestions, report

    proposals: list[dict[str, Any]] = []
    status = "ok"
    err: str | None = None
    if precomputed is not None:
        proposals = list(precomputed)
    else:
        docs = list_enrich_docs(leaf)
        blob_parts: list[str] = []
        budget = cfm_enrich_doc_chars()
        for p in docs:
            try:
                t = p.read_text(encoding="utf-8")
            except OSError:
                continue
            rel = str(p.relative_to(leaf)).replace("\\", "/")
            chunk = f"\n--- {rel} ---\n{t}"
            if sum(len(x) for x in blob_parts) + len(chunk) > budget:
                chunk = chunk[: max(0, budget - sum(len(x) for x in blob_parts))]
            blob_parts.append(chunk)
            if sum(len(x) for x in blob_parts) >= budget:
                break
        docs_blob = "".join(blob_parts)
        if allow_llm:
            proposals = _llm_proposals(prior, docs_blob)
        if not proposals:
            proposals = _heuristic_from_docs(leaf, prior_displays, budget)
            if not proposals:
                status = "failed" if allow_llm else "ok"
                err = "no_proposals" if status == "failed" else None

    accepted, drop_q, drop_n = _machine_filter(proposals, prior_ids=prior_ids)
    suggestions = {
        "schema_version": SCHEMA_AI_SUGGESTIONS,
        "leaf_ref": dict(prior.get("leaf_ref") or {}),
        "capabilities": accepted,
        "insufficiency_notes": [],
        "generated_at": _now(),
    }
    report = {
        "schema_version": "arw.cfm.enrich_report.v1",
        "status": status,
        "dropped_no_quote": drop_q,
        "dropped_noise": drop_n,
        "accepted": len(accepted),
        "error": err,
        "generated_at": _now(),
    }
    if write:
        d = ensure_cfm_dir(leaf)
        atomic_write_json(d / AI_SUGGESTIONS_NAME, suggestions)
        atomic_write_json(d / ENRICH_REPORT_NAME, report)
    return suggestions, report

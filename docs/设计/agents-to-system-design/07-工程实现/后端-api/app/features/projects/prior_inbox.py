# -*- coding: utf-8 -*-
"""
先验资料台 · E2 inbox 批准闸。

作用：候选读写、批准入 library、拒绝；Agent 结果不得绕过本闸直写库。
业务关联：锁定策略 §4.1 · §7.2；E2–E6 蓝图。
上游：controller / prior_agent_search。
下游：PriorWriter · prior_library.upload/fetch · candidates.json。
门禁：无 tier 或 noise 不得进默认可批集；approve 须 actor。
"""
from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from app.features.projects import prior_config, prior_library
from app.features.projects.prior_paths import (
    CANDIDATES_REL,
    ensure_prior_scaffold,
    flags_json_path,
    prior_root_for_label,
    resolve_system_label,
)
from app.features.projects.prior_writer import PriorWriter
from app.platform.errors import ArwError

_VALID_TIERS = frozenset({"core", "secondary", "aux"})


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _disabled() -> dict[str, Any]:
    return {
        "enabled": False,
        "reason": "prior_disabled",
        "candidates": [],
    }


def _root_writer(project_id: str) -> tuple[Path, PriorWriter]:
    flags_path = flags_json_path(
        prior_root_for_label(resolve_system_label(project_id), create=False)
    )
    if not prior_config.library_api_enabled(flags_path=flags_path):
        raise ArwError("ARW_GATE_BLOCKED", "prior_disabled")
    label = resolve_system_label(project_id)
    root = prior_root_for_label(label, create=True)
    ensure_prior_scaffold(root)
    return root, PriorWriter(root)


def _candidates_path(root: Path) -> Path:
    return root / CANDIDATES_REL


def repair_legacy_official_pending(
    candidates: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], bool]:
    """
    功能：兼容旧盘 — 官网探测缺 official_pending 时补闸。
    业务含义：pending 官网探测不得默认可批；不改 approved/rejected；
    已确认（sources.json:official / official_pending=False）不动。
    返回：(列表, 是否有改动)。
    """
    changed = False
    for c in candidates:
        if not isinstance(c, dict):
            continue
        if str(c.get("status") or "pending") != "pending":
            continue
        if str(c.get("channel") or "").lower() != "official":
            continue
        title = str(c.get("title") or "")
        summary = str(c.get("summary") or "")
        reason = str(c.get("reason") or "")
        if "sources.json:official" in reason:
            if "official_pending" not in c:
                c["official_pending"] = False
                changed = True
            continue
        if c.get("official_pending") is True:
            if c.get("approvable") is True:
                c["approvable"] = False
                changed = True
            continue
        if c.get("official_pending") is False:
            continue
        looks_probe = (
            "待人确认" in summary
            or "待确认" in summary
            or "官网探测" in title
            or "开放平台候选" in reason
            or c.get("approvable") is True
        )
        if looks_probe or "official_pending" not in c:
            c["official_pending"] = True
            c["approvable"] = False
            changed = True
    return candidates, changed


def read_candidates(root: Path) -> list[dict[str, Any]]:
    """
    功能：读 inbox/candidates.json；坏文件 → []。
    """
    path = _candidates_path(root)
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    return data if isinstance(data, list) else []


def write_candidates(writer: PriorWriter, candidates: list[dict[str, Any]]) -> None:
    """
    功能：原子写回候选列表。
    """
    path = _candidates_path(writer.prior_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    text = json.dumps(candidates, ensure_ascii=False, indent=2) + "\n"
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def normalize_candidate(raw: dict[str, Any]) -> dict[str, Any] | None:
    """
    功能：校验并规范化候选；缺 tier / noise → None（不进可批集）。
    业务含义：入库前再跑 §7.1 classify，防止未分类/攻击向漏入。
    """
    if not isinstance(raw, dict):
        return None
    # 延迟导入避免循环：search → inbox → search.classify
    from app.features.projects.prior_agent_search import classify_candidate

    classified = classify_candidate(raw)
    if not classified:
        return None
    if str(classified.get("kind") or "").lower() == "noise":
        return None
    tier = str(classified.get("tier") or "").strip().lower()
    if tier not in _VALID_TIERS:
        return None
    title = str(classified.get("title") or "").strip()
    url = str(classified.get("url") or "").strip()
    if not title:
        return None
    cid = str(classified.get("id") or "").strip() or f"c_{uuid.uuid4().hex[:10]}"
    host = str(classified.get("domain") or "")
    if not host and url:
        try:
            host = urlparse(url).hostname or ""
        except Exception:  # noqa: BLE001
            host = ""
    approvable = classified.get("approvable")
    if approvable is None:
        approvable = tier in {"core", "secondary"}
    return {
        "id": cid,
        "title": title,
        "url": url,
        "domain": host,
        "kind": str(classified.get("kind") or "api_doc"),
        "tier": tier,
        "version_hint": str(classified.get("version_hint") or ""),
        "summary": str(classified.get("summary") or ""),
        "search_keyword": str(classified.get("search_keyword") or raw.get("search_keyword") or ""),
        "channel": str(classified.get("channel") or ""),
        "status": str(raw.get("status") or classified.get("status") or "pending"),
        "reason": str(classified.get("reason") or ""),
        "approvable": bool(approvable),
        "official_pending": bool(
            classified.get("official_pending") or raw.get("official_pending")
        ),
    }


def list_inbox(project_id: str) -> dict[str, Any]:
    """
    功能：列出 inbox 候选（含已拒/已批历史，前端可滤）。
    """
    try:
        label = resolve_system_label(project_id)
    except ArwError:
        return _disabled()
    flags_path = flags_json_path(prior_root_for_label(label, create=False))
    if not prior_config.library_api_enabled(flags_path=flags_path):
        return _disabled()
    root, writer = _root_writer(project_id)
    cands = read_candidates(root)
    cands, repaired = repair_legacy_official_pending(cands)
    if repaired:
        with writer.locked():
            # 再读一次避免覆盖并发写入；只持久化 pending 官网闸字段
            latest = read_candidates(root)
            latest, _ = repair_legacy_official_pending(latest)
            write_candidates(writer, latest)
            cands = latest
    # 默认可批集：pending ∧ 非 noise ∧ approvable ∧ 非官网待确认；aux 可见但默认可批否
    return {
        "enabled": True,
        "candidates": cands,
        "approvable_ids": [
            c["id"]
            for c in cands
            if isinstance(c, dict)
            and c.get("status", "pending") == "pending"
            and c.get("kind") != "noise"
            and c.get("approvable") is True
            and not c.get("official_pending")
        ],
    }


def assert_url_matches_tab_channel(
    url: str,
    channel: str,
    *,
    from_connect: bool = False,
) -> None:
    """
    功能：手加地址须与当前 Tab 渠道一致，否则硬拦。
    channel=aux 不校验 host（辅助资料可任意 URL）。
    from_connect：连接配置 BASE_URL 进 OpenAPI 时，不要求 URL 含 openapi/swagger。
    """
    ch = str(channel or "").strip().lower()
    if ch in {"", "all"}:
        raise ArwError("ARW_VALIDATION_ERROR", "请在具体渠道 Tab 内添加，不能在「全部」添加")
    u = str(url or "").strip()
    if not re.match(r"^https?://", u, re.I):
        raise ArwError("ARW_VALIDATION_ERROR", "url 须为 http(s)")
    if ch == "aux":
        return
    try:
        parsed = urlparse(u)
        host = (parsed.hostname or "").lower().replace("www.", "")
        path = (parsed.path or "").lower()
    except Exception as exc:  # noqa: BLE001
        raise ArwError("ARW_VALIDATION_ERROR", f"url 无法解析：{exc}") from exc
    blob = f"{host}{path}"
    if ch == "github":
        if "github.com" not in host and "githubusercontent.com" not in host:
            raise ArwError(
                "ARW_VALIDATION_ERROR",
                "当前是 GitHub Tab：地址须为 github.com / raw.githubusercontent.com",
            )
        return
    if ch == "gitee":
        if "gitee.com" not in host:
            raise ArwError("ARW_VALIDATION_ERROR", "当前是 Gitee Tab：地址须为 gitee.com")
        return
    if ch == "openapi":
        if from_connect:
            # 连接 BASE_URL 常是站点根（无 openapi 字样），仍归档到 OpenAPI 夹
            if "github.com" in host or "githubusercontent.com" in host or "gitee.com" in host:
                raise ArwError(
                    "ARW_VALIDATION_ERROR",
                    "连接 BASE_URL 不能是 GitHub/Gitee；请填 WebAPI 站点根",
                )
            return
        if not re.search(r"openapi|swagger", blob, re.I):
            raise ArwError(
                "ARW_VALIDATION_ERROR",
                "当前是 OpenAPI Tab：地址须包含 openapi 或 swagger",
            )
        return
    if ch == "forum":
        if not re.search(r"bbs|forum|community|vip\.|/club", blob, re.I):
            raise ArwError(
                "ARW_VALIDATION_ERROR",
                "当前是社区 Tab：地址须像论坛/社区域名（bbs/forum/community 等）",
            )
        return
    if ch == "official":
        if "github.com" in host or "githubusercontent.com" in host or "gitee.com" in host:
            raise ArwError(
                "ARW_VALIDATION_ERROR",
                "当前是官网 Tab：不能使用 GitHub/Gitee 地址，请切到对应 Tab",
            )
        return
    raise ArwError("ARW_VALIDATION_ERROR", f"不支持的渠道 Tab：{channel}")


def add_manual_candidate(
    project_id: str,
    *,
    url: str,
    channel: str,
    actor_id: str,
    title: str | None = None,
    from_connect: bool = False,
) -> dict[str, Any]:
    """
    功能：人手加爬取地址 → inbox 候选（source=manual），归档到当前 Tab 渠道。
    业务含义：不入库；可被重新爬取覆盖缓存；下次 Agent 搜索保留 manual pending。
    from_connect：BASE_URL → OpenAPI 核心可批，可批准入库。
    """
    ch = str(channel or "").strip().lower()
    if from_connect:
        ch = "openapi"
    assert_url_matches_tab_channel(url, ch, from_connect=from_connect)
    u = str(url or "").strip()
    try:
        host = (urlparse(u).hostname or "").lower().replace("www.", "")
    except Exception:  # noqa: BLE001
        host = ""
    # aux Tab：强制 aux；其它 Tab 用渠道名，档位 secondary（可预览，默认可批看规则）
    if ch == "aux":
        tier = "aux"
        # 辅助资料仍记一个推断 channel 便于展示，但不影响 Tab（靠 tier）
        from app.features.projects.prior_fetch_plan import infer_channel

        ch_store = infer_channel(u) or "forum"
        if ch_store == "unknown":
            ch_store = "forum"
        kind = "sdk"
        approvable = False
    else:
        tier = "secondary" if ch in {"github", "gitee", "forum"} else "core"
        ch_store = ch
        kind = "sdk" if ch in {"github", "gitee"} else "api_doc"
        approvable = tier in {"core", "secondary"}

    src = "connect" if from_connect else "manual"
    reason = "connect_base_url" if from_connect else "manual_add"
    default_summary = (
        "连接配置 BASE_URL · OpenAPI 核心 · 可批准入库"
        if from_connect
        else "手动添加 · 点右上角爬取数据"
    )

    root, writer = _root_writer(project_id)
    display = (
        (title or "").strip()
        or (
            "OpenAPI · 连接配置 BASE_URL"
            if from_connect
            else (u.rstrip("/").rsplit("/", 1)[-1] or u)
        )
    )
    with writer.locked():
        cands = read_candidates(root)
        for c in cands:
            if not isinstance(c, dict):
                continue
            if str(c.get("url") or "").strip().rstrip("/") == u.rstrip("/"):
                # 同 URL：升为当前 Tab 渠道并标 manual，选中复用
                c["channel"] = ch_store
                c["tier"] = tier
                c["kind"] = kind
                c["source"] = src
                c["status"] = "pending"
                c["approvable"] = approvable
                c["official_pending"] = False
                c["title"] = display[:200]
                c["summary"] = default_summary
                c["reason"] = reason
                c["updated_at"] = _utc_now_iso()
                write_candidates(writer, cands)
                writer.append_approval(
                    {
                        "action": "manual_add_reuse",
                        "actor_id": actor_id,
                        "candidate_id": c.get("id"),
                        "url": u,
                        "channel": ch_store,
                        "from_connect": from_connect,
                    }
                )
                return {"enabled": True, "ok": True, "candidate": c, "reused": True}

        cid = f"man_{uuid.uuid4().hex[:10]}"
        doc = {
            "id": cid,
            "title": display[:200],
            "url": u,
            "domain": host,
            "kind": kind,
            "tier": tier,
            "version_hint": "连接配置" if from_connect else "手动添加",
            "summary": default_summary,
            "search_keyword": "",
            "channel": ch_store,
            "status": "pending",
            "reason": reason,
            "approvable": approvable,
            "official_pending": False,
            "source": src,
            "created_at": _utc_now_iso(),
        }
        cands.append(doc)
        write_candidates(writer, cands)
        writer.append_approval(
            {
                "action": "manual_add",
                "actor_id": actor_id,
                "candidate_id": cid,
                "url": u,
                "channel": ch_store,
                "from_connect": from_connect,
            }
        )
    return {"enabled": True, "ok": True, "candidate": doc, "reused": False}


def replace_inbox(
    project_id: str,
    *,
    candidates: list[dict[str, Any]],
    search_keyword: str,
    actor_id: str,
) -> dict[str, Any]:
    """
    功能：用新一轮搜索结果覆盖 pending；保留已批/已拒 + 手加 manual pending。
    """
    root, writer = _root_writer(project_id)
    with writer.locked():
        old = read_candidates(root)
        kept = [
            c
            for c in old
            if isinstance(c, dict)
            and (
                c.get("status") in {"approved", "rejected"}
                or (
                    str(c.get("status") or "pending") == "pending"
                    and str(c.get("source") or "") in {"manual", "connect"}
                )
            )
        ]
        kept_urls = {str(c.get("url") or "") for c in kept}
        approved_n = sum(
            1 for c in kept if isinstance(c, dict) and str(c.get("status")) == "approved"
        )
        normalized: list[dict[str, Any]] = []
        dropped = 0
        skipped_existing = 0
        for raw in candidates:
            n = normalize_candidate(raw)
            if not n:
                dropped += 1
                continue
            n["search_keyword"] = search_keyword
            n["status"] = "pending"
            if n["url"] and n["url"] in kept_urls:
                skipped_existing += 1
                continue
            normalized.append(n)
        # 排序：core → secondary → aux
        order = {"core": 0, "secondary": 1, "aux": 2}
        normalized.sort(key=lambda x: order.get(str(x.get("tier")), 9))
        merged = kept + normalized
        write_candidates(writer, merged)
        writer.append_approval(
            {
                "action": "search_inbox_replace",
                "actor_id": actor_id,
                "search_keyword": search_keyword,
                "accepted": len(normalized),
                "dropped": dropped,
                "skipped_existing": skipped_existing,
                "approved_kept": approved_n,
            }
        )
        # 返回给前端的可见 pending：新手加 + 本轮搜索（含 manual pending）
        visible = [
            c
            for c in merged
            if isinstance(c, dict) and str(c.get("status") or "pending") == "pending"
        ]
    return {
        "enabled": True,
        "accepted": len(normalized),
        "dropped": dropped,
        "skipped_existing": skipped_existing,
        "approved_kept": approved_n,
        "candidates": visible,
    }


def approve_candidate(
    project_id: str,
    candidate_id: str,
    *,
    actor_id: str,
    commit_fetch: bool = True,
    body_override: str | None = None,
) -> dict[str, Any]:
    """
    功能：人批准 → 拉取 URL 入 library（或无 URL 时写摘要 md）；记 approvals。
    业务含义：E2 真闸；aux 允许显式批准但不作默认可批；
    body_override 优先作为入库正文（跳过 URL fetch）。
    """
    root, writer = _root_writer(project_id)
    with writer.locked():
        cands = read_candidates(root)
        target = next(
            (c for c in cands if isinstance(c, dict) and c.get("id") == candidate_id),
            None,
        )
        if not target:
            raise ArwError("ARW_NOT_FOUND", f"candidate 不存在: {candidate_id}")
        if target.get("status") == "approved":
            return {"enabled": True, "already": True, "candidate": target}
        if target.get("kind") == "noise":
            raise ArwError("ARW_VALIDATION_ERROR", "noise 候选禁止批准入库")
        if target.get("official_pending"):
            raise ArwError(
                "ARW_VALIDATION_ERROR",
                "官网域待确认：请先 confirm_official 后再批准抓取",
            )
        tier = target.get("tier")
        if tier not in _VALID_TIERS:
            raise ArwError("ARW_VALIDATION_ERROR", "缺 tier，禁止批准")

    from app.features.projects.prior_fetch_plan import folder_for_channel

    folder = folder_for_channel(
        str(target.get("channel") or "") or None,
        tier=str(tier) if tier else None,
    )
    url = str(target.get("url") or "").strip()
    keyword = str(target.get("search_keyword") or "")
    doc_result: dict[str, Any] | None = None
    edited = body_override is not None and str(body_override).strip() != ""

    def _summary_upload(content: bytes | None = None) -> dict[str, Any]:
        if content is None:
            content = (
                f"# {target.get('title')}\n\n"
                f"- channel: {target.get('channel')}\n"
                f"- tier: {tier}\n"
                f"- domain: {target.get('domain')}\n"
                f"- url: {url}\n"
                f"- reason: {target.get('reason')}\n\n"
                f"{target.get('summary') or ''}\n"
            ).encode("utf-8")
        safe = str(target.get("title") or "note").replace("/", "_")[:64] + ".md"
        return prior_library.upload(
            project_id,
            filename=safe,
            content=content,
            folder=folder,
            actor_id=actor_id,
            mime="text/markdown",
            tier=str(tier) if tier in {"core", "secondary", "aux"} else None,
            kind=str(target.get("kind") or ""),
            search_keyword=keyword or None,
        )

    fetch_fallback = False
    fixture_on = str(__import__("os").environ.get("ARW_PRIOR_SEARCH_FIXTURE", "") or "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    fixture_url = fixture_on and (
        "example.local" in url
        or "example-org" in url
        or "example.net" in url
        or str(target.get("reason") or "").startswith("fixture_")
    )
    if edited:
        # 人改过正文：仍按 channel→Tab 夹名落盘，不改道辅助资料
        doc_result = _summary_upload(str(body_override).encode("utf-8"))
    elif fixture_url:
        # 夹具验收：无真网，摘要入库（G8）
        doc_result = _summary_upload()
    elif url.startswith("http") and commit_fetch:
        # 入库 = 预览缓存 1:1 迁到同名夹/文件；失败硬停，禁止摘要假入库
        doc_result = prior_library.fetch_url(
            project_id,
            url=url,
            folder=folder,
            actor_id=actor_id,
            tier=str(tier) if tier in {"core", "secondary", "aux"} else None,
            kind=str(target.get("kind") or ""),
            channel=str(target.get("channel") or "") or None,
            official_pending=bool(target.get("official_pending")),
            search_keyword=keyword or None,
            commit_approved=True,
            filename=None,
        )
        if not doc_result.get("doc") or doc_result.get("fetch_failed"):
            raise ArwError(
                "ARW_VALIDATION_ERROR",
                str(
                    doc_result.get("detail")
                    or doc_result.get("error")
                    or "缓存迁移失败：请先在查找步爬取核对，再按原夹名入库"
                ),
            )
    else:
        # 无 URL 的手工候选：写摘要笔记到 channel 对应夹
        doc_result = _summary_upload()

    with writer.locked():
        cands = read_candidates(root)
        for c in cands:
            if isinstance(c, dict) and c.get("id") == candidate_id:
                c["status"] = "approved"
                c["approved_at"] = _utc_now_iso()
                c["approved_by"] = actor_id
                if doc_result and doc_result.get("doc"):
                    c["doc_id"] = doc_result["doc"].get("id")
                target = c
                break
        write_candidates(writer, cands)
        writer.append_approval(
            {
                "action": "approve_inbox",
                "candidate_id": candidate_id,
                "actor_id": actor_id,
                "tier": tier,
                "doc_id": (doc_result or {}).get("doc", {}).get("id")
                if doc_result
                else None,
            }
        )
    return {
        "enabled": True,
        "ok": True,
        "fetch_fallback": fetch_fallback,
        "candidate": target,
        "doc": (doc_result or {}).get("doc"),
    }


def reject_candidate(
    project_id: str,
    candidate_id: str,
    *,
    actor_id: str,
    reason: str = "",
) -> dict[str, Any]:
    """
    功能：人拒绝候选；不写 library。
    """
    root, writer = _root_writer(project_id)
    with writer.locked():
        cands = read_candidates(root)
        target = None
        for c in cands:
            if isinstance(c, dict) and c.get("id") == candidate_id:
                c["status"] = "rejected"
                c["rejected_at"] = _utc_now_iso()
                c["rejected_by"] = actor_id
                c["reject_reason"] = reason
                target = c
                break
        if not target:
            raise ArwError("ARW_NOT_FOUND", f"candidate 不存在: {candidate_id}")
        write_candidates(writer, cands)
        writer.append_approval(
            {
                "action": "reject_inbox",
                "candidate_id": candidate_id,
                "actor_id": actor_id,
                "reason": reason,
            }
        )
    return {"enabled": True, "candidate": target}

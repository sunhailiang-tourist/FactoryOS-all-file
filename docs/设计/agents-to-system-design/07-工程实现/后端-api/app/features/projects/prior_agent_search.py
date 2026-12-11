# -*- coding: utf-8 -*-
"""
先验资料台 · E6 Agent 四渠道真搜（硬分类 · 写死渠道/三档）。

作用：按确认关键词在 GitHub/Gitee/官网探测/OpenAPI 检索，分档写入 inbox。
业务关联：锁定 §7.1；验收 AC-E6-*。
上游：POST /prior/search。
下游：prior_inbox.replace_inbox。
门禁：默认旗 off；攻击向→noise；非官方 GitHub/Gitee 无代码空仓丢弃；过宽 query 禁止；OpenAPI 失败不假标 core。
"""
from __future__ import annotations

import json
import os
import re
import uuid
from typing import Any
from urllib.parse import quote, urlencode, urlparse
from urllib.request import Request, urlopen

from app.features.projects import prior_config, prior_inbox
from app.features.projects.prior_paths import (
    SOURCES_REL,
    ensure_prior_scaffold,
    flags_json_path,
    prior_root_for_label,
    resolve_system_label,
)
from app.platform.errors import ArwError

_FETCH_TIMEOUT = 20

# §7.1.4 攻击/垃圾向 → noise（不进可批）
_EXPLOIT_RE = re.compile(
    r"rce|exploit|poc|memshell|webshell|unserialize|漏洞|木马|shellcode|cve-\d",
    re.I,
)
# 非官方 GitHub/Gitee：无实质代码（近似单文件/纯文档）→ 查找阶段直接丢弃
# 官方 org 白名单：仅来自项目 meta/sources.json（平台不内置厂商）
_TRIVIAL_REPO_MAX_KB = 200
_TRIVIAL_REPO_EMPTY_KB = 8
_NON_CODE_LANGS = frozenset({"", "markdown", "html", "text", "css", "scss", "less"})

_CHANNEL_LABEL = {
    "github": "GitHub",
    "gitee": "Gitee",
    "official": "官网",
    "openapi": "OpenAPI",
    "forum": "社区",
}
_KIND_LABEL = {
    "api_doc": "接口文档",
    "domain_model": "对象模型",
    "sdk": "SDK",
    "noise": "噪声",
}


def _display_title(channel: str, kind: str, title: str) -> str:
    """
    功能：候选展示名 = 渠道 · 文档类 · 原标题（已带前缀则不重复）。
    业务含义：列表按四渠道/分类可读，禁止只露 owner/repo。
    """
    t = str(title or "").strip()
    ch = _CHANNEL_LABEL.get(str(channel or "").lower(), str(channel or "未知"))
    kd = _KIND_LABEL.get(str(kind or "").lower(), str(kind or "资料"))
    prefix = f"{ch} · {kd}"
    if t.startswith(prefix) or t.startswith(f"{ch} ·"):
        return t
    return f"{prefix} · {t}" if t else prefix


_CORE_NAME_RE = re.compile(
    r"openapi|open[\s_-]?api|webapi|api[\s_-]?doc|developer|sdk[\s_-]?doc",
    re.I,
)
_SECONDARY_NAME_RE = re.compile(r"\bsdk\b|sample|example|demo|handbook|手册", re.I)


def _disabled(reason: str = "prior_disabled") -> dict[str, Any]:
    return {
        "enabled": False,
        "reason": reason,
        "ok": False,
        "candidates": [],
        "channels_run": [],
    }


def _http_json(url: str, *, timeout: float = _FETCH_TIMEOUT) -> Any:
    headers = {
        "User-Agent": "FactoryOS-ARW-PriorSearch/1.0",
        "Accept": "application/json",
    }
    # GitHub API：带工作区/环境 Token，避免匿名 60/h 限流
    if "api.github.com" in str(url):
        try:
            from adapters.github import resolve_github_token

            tok = resolve_github_token(project_id=None)
            if tok:
                headers["Authorization"] = f"Bearer {tok}"
                headers["Accept"] = "application/vnd.github+json"
        except Exception:  # noqa: BLE001
            pass
    req = Request(url, headers=headers, method="GET")
    with urlopen(req, timeout=timeout) as resp:  # noqa: S310
        raw = resp.read(2 * 1024 * 1024)
    return json.loads(raw.decode("utf-8", errors="replace"))


def _load_sources_doc(project_id: str) -> dict[str, Any]:
    """功能：加载项目 sources.json；缺则 {}。"""
    from app.features.projects.prior_paths import load_sources_doc

    label = resolve_system_label(project_id)
    root = prior_root_for_label(label, create=True)
    ensure_prior_scaffold(root)
    return load_sources_doc(root)


def _load_sources(project_id: str) -> list[dict[str, Any]]:
    """功能：仅 entries 列表（官网探针 / doc hub 用）。"""
    data = _load_sources_doc(project_id)
    entries = data.get("entries")
    return entries if isinstance(entries, list) else []


def _org_allowlist(sources: list[dict[str, Any]] | None = None, *, doc: dict[str, Any] | None = None) -> set[str]:
    """
    功能：官方 org 白名单（仅项目 sources，平台无内置厂商）。
    上游：run_agent_search；也可对已加载 doc 直接算。
    """
    from app.features.projects.prior_paths import sources_official_orgs

    if doc is not None:
        return sources_official_orgs(doc)
    # 兼容：仅传 entries 时仍收集 entry.org（无顶层 official_orgs）
    return sources_official_orgs({"entries": sources or []})


def _is_trivial_vcs_repo(raw: dict[str, Any]) -> bool:
    """
    功能：判断仓是否「几乎无代码 / 仅零星单文件或纯文档」。
    业务含义：查找资料时过滤噪声仓；官方 org 另判，本函数只看体积与语言信号。
    上游：GitHub/Gitee search item 映射到 raw.repo_size_kb / raw.repo_language。
    """
    try:
        size_kb = int(raw.get("repo_size_kb") if raw.get("repo_size_kb") is not None else -1)
    except (TypeError, ValueError):
        size_kb = -1
    lang = str(raw.get("repo_language") or "").strip().lower()
    if size_kb >= 0 and size_kb <= _TRIVIAL_REPO_EMPTY_KB:
        return True
    if size_kb >= 0 and size_kb <= _TRIVIAL_REPO_MAX_KB and lang in _NON_CODE_LANGS:
        return True
    # 无 size 时：仅有文档类语言也视为无代码仓
    if size_kb < 0 and lang in _NON_CODE_LANGS - {""}:
        return True
    if size_kb < 0 and not lang and bool(raw.get("repo_meta_seen")):
        # API 明确返回空 language 且未给 size → 按无代码处理
        return True
    return False


def classify_candidate(
    raw: dict[str, Any],
    *,
    org_allowlist: set[str] | None = None,
) -> dict[str, Any] | None:
    """
    功能：§7.1 硬分类；返回规范化候选或 None（丢弃）。
    业务含义：攻击向→noise；无白名单个人仓→aux 不可批；官方 API 语义→core。
    """
    if not isinstance(raw, dict):
        return None
    title = str(raw.get("title") or "")
    summary = str(raw.get("summary") or "")
    url = str(raw.get("url") or "").strip()
    channel = str(raw.get("channel") or "").strip().lower()
    blob = f"{title} {summary} {url}"
    allow = org_allowlist if org_allowlist is not None else set()

    # 攻击/垃圾
    if _EXPLOIT_RE.search(blob):
        ch_n = channel or "github"
        return {
            "id": str(raw.get("id") or f"n_{uuid.uuid4().hex[:8]}"),
            "title": _display_title(ch_n, "noise", title or url),
            "url": url,
            "domain": str(raw.get("domain") or ""),
            "kind": "noise",
            "tier": "aux",
            "channel": ch_n,
            "summary": summary[:400],
            "reason": str(raw.get("reason") or "exploit_blacklist"),
            "version_hint": str(raw.get("version_hint") or ""),
            "approvable": False,
            "status": "pending",
        }

    kind = str(raw.get("kind") or "api_doc").strip().lower()
    if kind == "noise":
        out = dict(raw)
        out["kind"] = "noise"
        out["tier"] = "aux"
        out["approvable"] = False
        return out

    # 解析 owner（github/gitee）
    owner = ""
    host = str(raw.get("domain") or "")
    try:
        parts = urlparse(url)
        host = host or (parts.hostname or "")
        segs = [s for s in (parts.path or "").split("/") if s]
        if segs:
            owner = segs[0].lower()
    except Exception:  # noqa: BLE001
        pass

    tier = str(raw.get("tier") or "").strip().lower()
    # 夹具模式：保留预设 tier（验收 T 档位），仍拦 noise
    fixture_on = str(os.environ.get("ARW_PRIOR_SEARCH_FIXTURE", "") or "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    if fixture_on and tier in {"core", "secondary", "aux"}:
        approvable = tier in {"core", "secondary"}
        title_out = _display_title(channel or "unknown", kind, title or url)
        return {
            "id": str(raw.get("id") or f"c_{uuid.uuid4().hex[:8]}"),
            "title": title_out,
            "url": url,
            "domain": host,
            "kind": kind,
            "tier": tier,
            "channel": channel or "github",
            "summary": summary[:400],
            "reason": str(raw.get("reason") or ""),
            "version_hint": str(raw.get("version_hint") or ""),
            "approvable": approvable,
            "status": str(raw.get("status") or "pending"),
            "search_keyword": str(raw.get("search_keyword") or ""),
        }
    # 官网探测 / openapi 渠道：默认 core（仍须非 exploit）
    if channel in {"official", "openapi"}:
        tier = "core"
        kind = kind if kind in {"api_doc", "domain_model"} else "api_doc"
    elif owner and owner in allow:
        # 白名单 org：SDK/样例 → secondary；文档名 → core
        if kind == "sdk" or _SECONDARY_NAME_RE.search(title) or _SECONDARY_NAME_RE.search(summary):
            tier = "secondary"
            kind = "sdk"
        elif _CORE_NAME_RE.search(title) or _CORE_NAME_RE.search(summary):
            tier = "core"
            kind = "api_doc"
        else:
            tier = "secondary"
            kind = kind or "sdk"
    elif channel in {"github", "gitee"}:
        # 个人/未知 org：最多 aux，不可因「API」字样升 core
        tier = "aux"
        kind = kind if kind else "sdk"
    elif _CORE_NAME_RE.search(title) or _CORE_NAME_RE.search(summary):
        tier = "core"
        kind = "api_doc"
    else:
        tier = tier if tier in {"core", "secondary", "aux"} else "aux"

    if tier not in {"core", "secondary", "aux"}:
        return None

    # 非官方 GitHub/Gitee + 无实质代码（单文件/纯文档）→ 不进资料列表
    is_official_org = bool(owner and owner in allow)
    if (
        channel in {"github", "gitee"}
        and not is_official_org
        and _is_trivial_vcs_repo(raw)
    ):
        return None

    # §7.1.4：对象模型启发（标题/摘要命中 → domain_model；归档夹按 channel/tier）
    if kind != "noise" and kind != "domain_model":
        from app.features.projects.prior_fetch_plan import suggest_kind_from_text

        hinted = suggest_kind_from_text(title, summary, url)
        if hinted == "domain_model":
            kind = "domain_model"

    approvable = tier in {"core", "secondary"}
    title_out = _display_title(channel or "unknown", kind, title or url)
    return {
        "id": str(raw.get("id") or f"c_{uuid.uuid4().hex[:8]}"),
        "title": title_out,
        "url": url,
        "domain": host,
        "kind": kind,
        "tier": tier,
        "channel": channel or "github",
        "summary": summary[:400],
        "reason": str(raw.get("reason") or ""),
        "version_hint": str(raw.get("version_hint") or ""),
        "approvable": approvable,
        "status": str(raw.get("status") or "pending"),
        "search_keyword": str(raw.get("search_keyword") or ""),
    }


# 兼容验收旧名
_classify_candidate = classify_candidate


def _fixture_candidates(keyword: str) -> list[dict[str, Any]]:
    """单测分档夹具；含 noise 应被丢弃。"""
    kw = keyword.strip() or "demo"
    return [
        {
            "id": f"fx_core_{uuid.uuid4().hex[:6]}",
            "title": f"{kw} · OpenAPI / 开放接口（夹具）",
            "url": f"https://open.example.local/{quote(kw)}/openapi.md",
            "domain": "open.example.local",
            "kind": "api_doc",
            "tier": "core",
            "channel": "openapi",
            "summary": "夹具：必要核心 · API 文档",
            "reason": "fixture_core",
        },
        {
            "id": f"fx_sec_{uuid.uuid4().hex[:6]}",
            "title": "example-org/product-webapi-sdk",
            "url": "https://github.com/example-org/product-webapi-sdk",
            "domain": "github.com",
            "kind": "sdk",
            "tier": "secondary",
            "channel": "github",
            "summary": "夹具：次要 · 官方 org SDK 样例",
            "reason": "fixture_secondary",
        },
        {
            "id": f"fx_aux_{uuid.uuid4().hex[:6]}",
            "title": f"{kw} · 版本说明（夹具）",
            "url": f"https://github.com/example/{quote(kw)}-notes",
            "domain": "github.com",
            "kind": "sdk",
            "tier": "aux",
            "channel": "github",
            "summary": "夹具：辅助",
            "reason": "fixture_aux",
        },
        {
            "id": f"fx_noise_{uuid.uuid4().hex[:6]}",
            "title": f"{kw} · 论坛散帖（应丢弃）",
            "url": "https://bbs.example.net/thread/1",
            "domain": "bbs.example.net",
            "kind": "noise",
            "tier": "aux",
            "channel": "forum",
            "summary": "夹具 noise",
            "reason": "fixture_noise",
        },
        {
            "id": f"fx_rce_{uuid.uuid4().hex[:6]}",
            "title": f"Someone/SomeErp-Unserialize-RCE",
            "url": "https://github.com/Someone/SomeErp-Unserialize-RCE",
            "domain": "github.com",
            "kind": "sdk",
            "tier": "secondary",
            "channel": "github",
            "summary": "POC&&EXP",
            "reason": "should_be_noise",
        },
    ]


def _search_github(
    keyword: str, *, org_allowlist: set[str]
) -> tuple[list[dict[str, Any]], str | None]:
    """
    收紧检索：文档/OpenAPI/官方 SDK 语义；禁止 API OR SDK 宽灌。
    """
    # 专用查询：openapi/developer doc；再补官方 org 限定（若有）
    queries = [
        f"{keyword} openapi in:name,description,readme",
        f"{keyword} webapi OR \"开放接口\" in:name,description",
    ]
    if org_allowlist:
        org_q = " OR ".join(f"org:{o}" for o in sorted(org_allowlist)[:8])
        queries.append(f"{keyword} ({org_q})")

    out: list[dict[str, Any]] = []
    last_err: str | None = None
    seen: set[str] = set()
    for q_raw in queries:
        q = quote(q_raw)
        url = f"https://api.github.com/search/repositories?q={q}&per_page=5"
        try:
            data = _http_json(url)
        except Exception as exc:  # noqa: BLE001
            last_err = f"github:{type(exc).__name__}"
            continue
        for item in (data.get("items") or [])[:5]:
            if not isinstance(item, dict):
                continue
            full = str(item.get("full_name") or "")
            html = str(item.get("html_url") or "")
            if not html or html in seen:
                continue
            seen.add(html)
            raw = {
                "id": f"gh_{item.get('id') or uuid.uuid4().hex[:8]}",
                "title": full or html,
                "url": html,
                "domain": "github.com",
                "kind": "sdk",
                "tier": "secondary",
                "channel": "github",
                "summary": str(item.get("description") or "")[:400],
                "reason": f"github_search:{keyword}",
                "version_hint": str(item.get("default_branch") or ""),
                "fork": bool(item.get("fork")),
                "repo_size_kb": item.get("size"),
                "repo_language": item.get("language"),
                "repo_meta_seen": True,
            }
            classified = classify_candidate(raw, org_allowlist=org_allowlist)
            if classified:
                out.append(classified)
        if len(out) >= 8:
            break
    return out, last_err


def _search_gitee(
    keyword: str, *, org_allowlist: set[str]
) -> tuple[list[dict[str, Any]], str | None]:
    qs = urlencode({"q": f"{keyword} openapi", "per_page": 5, "page": 1})
    url = f"https://gitee.com/api/v5/search/repositories?{qs}"
    try:
        data = _http_json(url)
    except Exception as exc:  # noqa: BLE001
        return [], f"gitee:{type(exc).__name__}"
    items = data if isinstance(data, list) else (data.get("items") or [])
    out: list[dict[str, Any]] = []
    for item in items[:5]:
        if not isinstance(item, dict):
            continue
        full = str(item.get("full_name") or item.get("path_with_namespace") or "")
        html = str(item.get("html_url") or item.get("url") or "")
        raw = {
            "id": f"gt_{item.get('id') or uuid.uuid4().hex[:8]}",
            "title": full or html,
            "url": html,
            "domain": "gitee.com",
            "kind": "sdk",
            "tier": "secondary",
            "channel": "gitee",
            "summary": str(item.get("description") or "")[:400],
            "reason": f"gitee_search:{keyword}",
            "repo_size_kb": item.get("size") if item.get("size") is not None else item.get("size_kb"),
            "repo_language": item.get("language"),
            "repo_meta_seen": True,
        }
        classified = classify_candidate(raw, org_allowlist=org_allowlist)
        if classified:
            out.append(classified)
    return out, None


def _official_probe(keyword: str, sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    官网渠道：sources 已登记 → 可批；关键词探测 → official_pending（待人 confirm_official）。
    未确认不得当权威抓取；整次 search 不因官网未确认而 ok:false。
    """
    out: list[dict[str, Any]] = []
    _ = keyword  # 官网探测不再按关键词注入固定站
    for e in sources:
        if not isinstance(e, dict):
            continue
        if str(e.get("channel") or "") != "official":
            continue
        host = str(e.get("host") or "")
        base = str(e.get("base_url") or (f"https://{host}" if host else ""))
        if not base:
            continue
        raw = {
            "id": f"of_{e.get('id') or uuid.uuid4().hex[:6]}",
            "title": f"项目源 · 官网 {host}",
            "url": base,
            "domain": host,
            "kind": "api_doc",
            "tier": "core",
            "channel": "official",
            "summary": str(e.get("notes") or "sources.json official"),
            "reason": "sources.json:official",
        }
        c = classify_candidate(raw)
        if c:
            c["official_pending"] = False
            c["approvable"] = True
            out.append(c)
    return out


def _doc_hub_candidates(keyword: str, sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    功能：按关键词注入官方文档枢纽候选（OpenAPI 中心 / Wiki / 社区）。
    业务含义：四渠道列表必须能直接点到文档站，而不是只剩 GitHub 仓名。
    """
    out: list[dict[str, Any]] = []
    _ = keyword  # 枢纽不再按关键词注入固定站
    # sources.docs_url 登记
    for e in sources:
        if not isinstance(e, dict):
            continue
        docs = str(e.get("docs_url") or e.get("docs_path") or "").strip()
        host = str(e.get("host") or "").strip()
        if not docs.startswith("http"):
            continue
        raw = {
            "id": f"hub_docs_{e.get('id') or uuid.uuid4().hex[:6]}",
            "title": f"{host or '官网'} · 帮助/文档站",
            "url": docs,
            "domain": (urlparse(docs).hostname or host or ""),
            "kind": "api_doc",
            "tier": "core",
            "channel": "official",
            "summary": "来自 sources.json docs_url",
            "reason": "sources.json:docs_url",
        }
        c = classify_candidate(raw)
        if c:
            c["official_pending"] = False
            c["approvable"] = True
            out.append(c)
    return out


def confirm_official(
    project_id: str,
    *,
    host: str,
    base_url: str = "",
    actor_id: str,
    candidate_id: str | None = None,
) -> dict[str, Any]:
    """
    功能：人点选确认官网域 → 写入 sources.json channel=official。
    业务含义：确认后该域可作稳定 official；同步翻 inbox 同域候选为可批。
    """
    host_s = str(host or "").strip().lower().lstrip(".")
    if not host_s:
        raise ArwError("ARW_VALIDATION_ERROR", "host 不能为空")
    label = resolve_system_label(project_id)
    flags_path = flags_json_path(prior_root_for_label(label, create=False))
    if not prior_config.is_prior_enabled(flags_path=flags_path):
        return _disabled()
    if not prior_config.library_api_enabled(flags_path=flags_path):
        return _disabled("prior_library_disabled")

    root = prior_root_for_label(label, create=True)
    ensure_prior_scaffold(root)
    path = root / SOURCES_REL
    data: dict[str, Any] = {"entries": []}
    if path.is_file():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except (OSError, json.JSONDecodeError):
            data = {"entries": []}
    entries = data.get("entries")
    if not isinstance(entries, list):
        entries = []
        data["entries"] = entries

    base = str(base_url or "").strip() or f"https://{host_s}"
    already = False
    for e in entries:
        if not isinstance(e, dict):
            continue
        if (
            str(e.get("channel") or "") == "official"
            and str(e.get("host") or "").lower().lstrip(".") == host_s
        ):
            already = True
            e["base_url"] = base
            e["confirmed_by"] = actor_id
            break
    if not already:
        entries.append(
            {
                "id": f"official_{host_s.replace('.', '_')}",
                "channel": "official",
                "host": host_s,
                "base_url": base,
                "notes": "confirm_official",
                "confirmed_by": actor_id,
            }
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # 翻 inbox：同域 / 指定 candidate 的 official_pending → 可批
    flipped = 0
    from app.features.projects.prior_writer import PriorWriter

    writer = PriorWriter(root)
    with writer.locked():
        cands = prior_inbox.read_candidates(root)
        for c in cands:
            if not isinstance(c, dict):
                continue
            dom = str(c.get("domain") or "").lower()
            match_id = bool(candidate_id) and c.get("id") == candidate_id
            match_host = dom == host_s
            if not (match_id or match_host):
                continue
            if (
                c.get("channel") == "official"
                or c.get("official_pending")
                or match_id
            ):
                c["official_pending"] = False
                c["approvable"] = True
                flipped += 1
        prior_inbox.write_candidates(writer, cands)
        writer.append_approval(
            {
                "action": "confirm_official",
                "host": host_s,
                "base_url": base,
                "actor_id": actor_id,
                "flipped": flipped,
                "candidate_id": candidate_id,
            }
        )

    return {
        "enabled": True,
        "ok": True,
        "host": host_s,
        "base_url": base,
        "already": already,
        "flipped": flipped,
    }


def _openapi_search(
    keyword: str, *, org_allowlist: set[str]
) -> tuple[list[dict[str, Any]], str | None]:
    """
    OpenAPI 渠道：仅接受明确 openapi/swagger 语义命中；失败不假标 core。
    """
    q = quote(f"{keyword} openapi OR swagger in:name,description")
    url = f"https://api.github.com/search/repositories?q={q}&per_page=5"
    try:
        data = _http_json(url)
    except Exception as exc:  # noqa: BLE001
        return [], f"openapi:{type(exc).__name__}"
    out: list[dict[str, Any]] = []
    for item in (data.get("items") or [])[:5]:
        if not isinstance(item, dict):
            continue
        full = str(item.get("full_name") or "")
        html = str(item.get("html_url") or "")
        desc = str(item.get("description") or "")
        # 必须名称/描述含 openapi|swagger，否则丢弃（禁止杂仓冒充）
        if not re.search(r"openapi|swagger", f"{full} {desc}", re.I):
            continue
        raw = {
            "id": f"oa_{item.get('id') or uuid.uuid4().hex[:8]}",
            "title": full or html,
            "url": html,
            "domain": "github.com",
            "kind": "api_doc",
            "tier": "core",
            "channel": "openapi",
            "summary": desc[:400],
            "reason": f"openapi_repo_search:{keyword}",
            "repo_size_kb": item.get("size"),
            "repo_language": item.get("language"),
            "repo_meta_seen": True,
        }
        c = classify_candidate(raw, org_allowlist=org_allowlist)
        if c and c.get("kind") != "noise":
            # 渠道强制 openapi + core（非 noise）
            c["channel"] = "openapi"
            c["tier"] = "core"
            c["kind"] = "api_doc"
            c["approvable"] = True
            out.append(c)
    return out, None


def _norm_url_key(url: str) -> str:
    """去重键：小写、去尾斜杠、去 .git。"""
    u = str(url or "").strip().lower().rstrip("/")
    if u.endswith(".git"):
        u = u[:-4]
    return u


def _dedupe_cross_channel(cands: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    功能：跨 github/openapi 等同 URL 去重。
    业务含义：同仓只留一条；优先级 openapi>official>github>gitee；同渠 core>secondary>aux。
    """
    ch_rank = {"openapi": 0, "official": 1, "github": 2, "gitee": 3, "forum": 9}
    tier_rank = {"core": 0, "secondary": 1, "aux": 2}
    best: dict[str, dict[str, Any]] = {}
    for c in cands:
        if not isinstance(c, dict):
            continue
        key = _norm_url_key(str(c.get("url") or ""))
        if not key:
            continue
        prev = best.get(key)
        if prev is None:
            best[key] = c
            continue
        score_new = (
            ch_rank.get(str(c.get("channel") or ""), 5),
            tier_rank.get(str(c.get("tier") or ""), 5),
        )
        score_old = (
            ch_rank.get(str(prev.get("channel") or ""), 5),
            tier_rank.get(str(prev.get("tier") or ""), 5),
        )
        if score_new < score_old:
            best[key] = c
    # 稳定：按原顺序吐出赢家
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for c in cands:
        if not isinstance(c, dict):
            continue
        key = _norm_url_key(str(c.get("url") or ""))
        if not key or key in seen:
            continue
        winner = best.get(key)
        if winner is None:
            continue
        seen.add(key)
        out.append(winner)
    return out


def run_agent_search(
    project_id: str,
    *,
    keyword: str,
    actor_id: str,
    include_forum_aux: bool = False,
) -> dict[str, Any]:
    """
    功能：四渠道搜 → classify → inbox（noise 由 replace 丢弃）。
    """
    kw = str(keyword or "").strip()
    if not kw:
        raise ArwError("ARW_VALIDATION_ERROR", "查找关键词不能为空")

    label = resolve_system_label(project_id)
    flags_path = flags_json_path(prior_root_for_label(label, create=False))
    if not prior_config.is_prior_enabled(flags_path=flags_path):
        return _disabled()
    if not prior_config.is_prior_agent_search_enabled(flags_path=flags_path):
        return _disabled("agent_search_disabled")
    if not prior_config.library_api_enabled(flags_path=flags_path):
        return _disabled("prior_library_disabled")

    channels_run: list[str] = []
    reasons: list[str] = []
    collected: list[dict[str, Any]] = []

    if prior_config.search_fixture_mode():
        for raw in _fixture_candidates(kw):
            c = classify_candidate(raw)
            if c:
                collected.append(c)
        channels_run = ["fixture"]
        inbox_res = prior_inbox.replace_inbox(
            project_id,
            candidates=collected,
            search_keyword=kw,
            actor_id=actor_id,
        )
        return {
            "enabled": True,
            "ok": True,
            "fixture": True,
            "search_keyword": kw,
            "channels_run": channels_run,
            "reasons": [],
            "accepted": inbox_res.get("accepted"),
            "dropped": inbox_res.get("dropped"),
            "skipped_existing": inbox_res.get("skipped_existing"),
            "approved_kept": inbox_res.get("approved_kept"),
            "candidates": inbox_res.get("candidates") or [],
        }

    sources_doc = _load_sources_doc(project_id)
    sources = (
        sources_doc.get("entries")
        if isinstance(sources_doc.get("entries"), list)
        else []
    )
    allow = _org_allowlist(doc=sources_doc)

    gh, e1 = _search_github(kw, org_allowlist=allow)
    channels_run.append("github")
    collected.extend(gh)
    if e1:
        reasons.append(e1)

    gt, e2 = _search_gitee(kw, org_allowlist=allow)
    channels_run.append("gitee")
    collected.extend(gt)
    if e2:
        reasons.append(e2)

    channels_run.append("official")
    collected.extend(_official_probe(kw, sources))
    # 官网/OpenAPI/Wiki/社区文档枢纽（与 GitHub 仓并列进 inbox，禁止只埋在 README 链接里）
    collected.extend(_doc_hub_candidates(kw, sources))

    oa, e3 = _openapi_search(kw, org_allowlist=allow)
    channels_run.append("openapi")
    collected.extend(oa)
    if e3:
        reasons.append(e3)

    if include_forum_aux:
        channels_run.append("forum_skipped_default")
        reasons.append("forum_aux_not_auto_ingested")

    if not collected and reasons:
        return {
            "enabled": True,
            "ok": False,
            "search_keyword": kw,
            "channels_run": channels_run,
            "reasons": reasons,
            "candidates": [],
            "accepted": 0,
            "dropped": 0,
        }

    # 跨渠道 URL 去重：同链保留更高档 / openapi 优于 github
    collected = _dedupe_cross_channel(collected)

    inbox_res = prior_inbox.replace_inbox(
        project_id,
        candidates=collected,
        search_keyword=kw,
        actor_id=actor_id,
    )
    return {
        "enabled": True,
        "ok": True,
        "search_keyword": kw,
        "channels_run": channels_run,
        "reasons": reasons,
        "accepted": inbox_res.get("accepted"),
        "dropped": inbox_res.get("dropped"),
        "skipped_existing": inbox_res.get("skipped_existing"),
        "approved_kept": inbox_res.get("approved_kept"),
        "candidates": inbox_res.get("candidates") or [],
    }

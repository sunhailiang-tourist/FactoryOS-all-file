# -*- coding: utf-8 -*-
"""
连接配置 · 通用鉴权抓取（WebAPI / 需登录站点）。

作用：按 connect.env 登录（或带 Token）→ 带会话抓目标 URL；站点根则扩抓文档类路径与外链。
业务关联：先验资料台「爬取数据」鉴权分支；无厂商专用文案。
上游：prior_library.fetch_url。
下游：urllib HTTP。
门禁：密钥只读自连接配置；预览正文不含口令。
"""
from __future__ import annotations

import json
import re
from http.cookiejar import CookieJar
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import HTTPCookieProcessor, Request, build_opener

# 站点根时尝试的通用文档入口（相对 BASE_URL；偏 OpenAPI/Swagger 优先）
_DOC_PATH_CANDIDATES = (
    "/openapi.json",
    "/openapi.yaml",
    "/v3/api-docs",
    "/v2/api-docs",
    "/api-docs",
    "/swagger",
    "/swagger-ui",
    "/swagger-ui/index.html",
    "/swagger/index.html",
    "/docs",
    "/help",
    "/api",
    "/webapi",
    "/ApiDoc",
    "/ApiHome",
)

_HREF_RE = re.compile(
    r"""(?is)href\s*=\s*["']([^"']+)["']|\]\((https?://[^)\s]+)\)"""
)
_VALUABLE_RE = re.compile(
    r"(?:api|openapi|swagger|webapi|接口|文档|wiki|help|/doc|sdk|手册|指南|reference)",
    re.I,
)
_MAX_DOC_PAGES = 6
_ENGINE = "connect_auth"


def _env_get(env: dict[str, str], *keys: str) -> str:
    for k in keys:
        v = (env.get(k) or "").strip()
        if v:
            return v
    return ""


def _base(env: dict[str, str]) -> str:
    return _env_get(env, "BASE_URL", "KINGDEE_BASE_URL", "WEB_URL").rstrip("/")


def _login_paths(env: dict[str, str]) -> list[str]:
    """
    功能：解析登录相对/绝对路径列表（配置驱动，无写死厂商）。
    业务含义：LOGIN_URL 优先；否则 LOGIN_PATHS 逗号分隔。
    """
    single = _env_get(env, "LOGIN_URL", "AUTH_LOGIN_URL")
    if single:
        return [single]
    raw = _env_get(env, "LOGIN_PATHS", "AUTH_LOGIN_PATHS")
    if not raw:
        return []
    return [p.strip() for p in raw.split(",") if p.strip()]


def _success_payload(data: Any) -> bool:
    if not isinstance(data, dict):
        return False
    if data.get("IsSuccessByAPI") is True:
        return True
    if data.get("success") is True or data.get("ok") is True:
        return True
    lrt = data.get("LoginResultType")
    if lrt in (1, "1", True):
        return True
    code = data.get("code")
    if code in (0, "0", 200, "200"):
        return True
    return False


_LOGIN_BODY_VARS = (
    "USERNAME",
    "PASSWORD",
    "APP_ID",
    "APP_SECRET",
    "ACCT_ID",
    "LCID",
)


def _default_login_bodies(env: dict[str, str]) -> list[dict[str, Any]]:
    """无 LOGIN_BODY 时的兼容默认体（acctID/appId/password 形状）。"""
    acct = _env_get(env, "ACCT_ID", "KINGDEE_ACCT_ID")
    user = _env_get(env, "USERNAME", "KINGDEE_USERNAME")
    password = _env_get(env, "PASSWORD", "KINGDEE_PASSWORD")
    app_id = _env_get(env, "APP_ID", "KINGDEE_APP_ID")
    app_secret = _env_get(env, "APP_SECRET", "KINGDEE_APP_SECRET")
    try:
        lcid = int(_env_get(env, "LCID", "KINGDEE_LCID") or "2052")
    except ValueError:
        lcid = 2052

    bodies: list[dict[str, Any]] = []
    if app_id and app_secret:
        bodies.append(
            {
                "acctID": acct,
                "username": user,
                "appId": app_id,
                "appSecret": app_secret,
                "lcid": lcid,
            }
        )
    if password:
        bodies.append(
            {
                "acctID": acct,
                "username": user,
                "password": password,
                "lcid": lcid,
            }
        )
    return bodies


def _login_bodies(env: dict[str, str]) -> list[dict[str, Any]]:
    """
    功能：组装登录 JSON 体列表。
    优先 LOGIN_BODY 模板（${USERNAME} 等）；否则默认兼容体。
    """
    raw = _env_get(env, "LOGIN_BODY", "AUTH_LOGIN_BODY")
    if raw:
        rendered = raw
        for key in _LOGIN_BODY_VARS:
            val = _env_get(env, key, f"KINGDEE_{key}")
            rendered = rendered.replace(f"${{{key}}}", val)
        try:
            parsed = json.loads(rendered)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"LOGIN_BODY 不是合法 JSON：{exc}") from exc
        if isinstance(parsed, list):
            return [x for x in parsed if isinstance(x, dict)]
        if isinstance(parsed, dict):
            return [parsed]
        raise RuntimeError("LOGIN_BODY 须为 JSON 对象或对象数组")
    return _default_login_bodies(env)


def _auth_mode(env: dict[str, str]) -> str:
    mode = _env_get(env, "AUTH_MODE").lower()
    if mode in {"bearer", "json_login", "auto"}:
        return mode
    return "auto"


def login_session(
    env: dict[str, str],
    *,
    timeout_sec: float = 30.0,
) -> tuple[Any, dict[str, Any]]:
    """
    功能：建立带 Cookie 的 opener；Token 模式则无 Cookie 登录。
    返回：(opener, info)。
    """
    base = _base(env)
    if not base:
        raise RuntimeError("缺少 BASE_URL")

    jar = CookieJar()
    opener = build_opener(HTTPCookieProcessor(jar))
    token = _env_get(env, "API_TOKEN", "BEARER_TOKEN", "TOKEN")
    mode = _auth_mode(env)
    if mode == "bearer":
        if not token:
            raise RuntimeError("AUTH_MODE=bearer 但缺少 API_TOKEN/BEARER_TOKEN")
        return opener, {
            "ok": True,
            "base_url": base,
            "auth_mode": "bearer",
            "token": True,
        }
    if mode == "auto" and token:
        return opener, {
            "ok": True,
            "base_url": base,
            "auth_mode": "bearer",
            "token": True,
        }

    paths = _login_paths(env)
    bodies = _login_bodies(env)
    if not paths:
        raise RuntimeError(
            "连接配置缺少 LOGIN_URL 或 LOGIN_PATHS（WebAPI 登录地址，见 connect.env.example）"
        )
    if not bodies:
        raise RuntimeError("连接配置缺少 APP_SECRET/PASSWORD（或 API_TOKEN / LOGIN_BODY）")

    last_err = "login_failed"
    attempts: list[dict[str, Any]] = []
    for path in paths:
        login_url = path if re.match(r"^https?://", path, re.I) else f"{base}/{path.lstrip('/')}"
        for body in bodies:
            req = Request(
                login_url,
                data=json.dumps(body).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                method="POST",
            )
            try:
                with opener.open(req, timeout=timeout_sec) as resp:
                    raw = resp.read(2_000_000)
                text = raw.decode("utf-8", errors="replace")
                try:
                    data: Any = json.loads(text)
                except json.JSONDecodeError:
                    data = {"raw": text[:500]}
                ok = _success_payload(data)
                msg = ""
                if isinstance(data, dict):
                    msg = str(data.get("Message") or data.get("message") or "")[:200]
                attempts.append({"url": login_url, "ok": ok, "message": msg})
                if ok:
                    return opener, {
                        "ok": True,
                        "base_url": base,
                        "auth_mode": "json_login",
                        "login_url": login_url,
                        "attempts": attempts,
                        "session": _sanitize_json(data),
                    }
                last_err = msg or last_err
            except (HTTPError, URLError, TimeoutError, OSError) as exc:
                attempts.append({"url": login_url, "ok": False, "message": str(exc)[:200]})
                last_err = str(exc)[:200]
    raise RuntimeError(f"登录失败：{last_err}")


def _request_headers(env: dict[str, str]) -> dict[str, str]:
    h = {
        "User-Agent": "ARW-PriorConnect/1.0",
        "Accept": "text/html,application/json,application/yaml,*/*",
    }
    token = _env_get(env, "API_TOKEN", "BEARER_TOKEN", "TOKEN")
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def _sanitize_json(data: Any) -> Any:
    """去掉 token/secret/password 等敏感字段后的结构副本。"""
    if isinstance(data, dict):
        out: dict[str, Any] = {}
        for k, v in data.items():
            lk = str(k).lower()
            if any(s in lk for s in ("token", "secret", "password", "pwd", "cookie")):
                continue
            out[str(k)] = _sanitize_json(v)
        return out
    if isinstance(data, list):
        return [_sanitize_json(x) for x in data[:200]]
    return data


def _session_markdown(info: dict[str, Any]) -> str:
    sess = info.get("session")
    if not sess:
        return ""
    pretty = json.dumps(sess, ensure_ascii=False, indent=2)
    return (
        "# 鉴权会话元数据\n\n"
        f"> login：`{info.get('login_url') or info.get('auth_mode')}`\n\n"
        f"```json\n{pretty[:120000]}\n```\n"
    )


def _parse_doc_fetch(env: dict[str, str]) -> list[dict[str, Any]]:
    """
    功能：解析 DOC_FETCH（JSON 数组）与 DOC_PATHS（逗号 GET）。
    项：{method, path|url, body?, title?}
    """
    items: list[dict[str, Any]] = []
    raw = _env_get(env, "DOC_FETCH", "DOC_FETCH_JSON")
    if raw:
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = None
        if isinstance(parsed, list):
            for it in parsed:
                if isinstance(it, dict) and (it.get("path") or it.get("url")):
                    items.append(it)
    for path in [
        p.strip()
        for p in _env_get(env, "DOC_PATHS").split(",")
        if p.strip()
    ]:
        items.append({"method": "GET", "path": path})
    return items


def _fetch_configured(
    opener: Any,
    *,
    base: str,
    env: dict[str, str],
    timeout_sec: float,
) -> list[dict[str, Any]]:
    """按 DOC_FETCH / DOC_PATHS 抓取，返回 ok 的子结果列表（含 data 供目录）。"""
    out: list[dict[str, Any]] = []
    for it in _parse_doc_fetch(env)[:_MAX_DOC_PAGES]:
        method = str(it.get("method") or "GET").upper()
        path = str(it.get("path") or it.get("url") or "").strip()
        if not path:
            continue
        url = path if re.match(r"^https?://", path, re.I) else f"{base.rstrip('/')}/{path.lstrip('/')}"
        title = str(it.get("title") or url)
        if method == "POST":
            body = it.get("body", {})
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            req = Request(
                url,
                data=data,
                headers={
                    **_request_headers(env),
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            try:
                with opener.open(req, timeout=timeout_sec) as resp:
                    raw = resp.read(2 * 1024 * 1024)
                    final = resp.geturl()
                    ctype = resp.headers.get("Content-Type", "")
            except (HTTPError, URLError, TimeoutError, OSError):
                continue
            text = raw.decode("utf-8", errors="replace")
            parsed: Any = None
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError:
                parsed = None
            md = _html_or_json_to_md(text, final=final, ctype=ctype or "application/json")
            md = f"## {title}\n\n" + md
            if len(md.strip()) < 80:
                continue
            out.append(
                {
                    "ok": True,
                    "url": url,
                    "final_url": final,
                    "markdown": md,
                    "chars": len(md),
                    "data": parsed,
                    "title": title,
                    "source": final,
                }
            )
        else:
            sub = _fetch_one(opener, url, env=env, timeout_sec=timeout_sec)
            if not sub.get("ok"):
                continue
            md = f"## {title}\n\n" + str(sub.get("markdown") or "")
            if len(md.strip()) < 80:
                continue
            parsed = None
            raw_text = str(sub.get("raw_text") or "")
            try:
                parsed = json.loads(raw_text)
            except json.JSONDecodeError:
                parsed = None
            sub["markdown"] = md
            sub["data"] = parsed
            sub["title"] = title
            sub["source"] = str(sub.get("final_url") or url)
            out.append(sub)
    return out


def _html_or_json_to_md(text: str, *, final: str, ctype: str) -> str:
    if "json" in (ctype or "").lower() or text.lstrip().startswith(("{", "[")):
        try:
            pretty = json.dumps(json.loads(text), ensure_ascii=False, indent=2)
        except json.JSONDecodeError:
            pretty = text
        return f"# 鉴权抓取（JSON）\n\n> 来源：{final}\n\n```json\n{pretty[:180000]}\n```\n"
    if "yaml" in (ctype or "").lower() or final.endswith((".yaml", ".yml")):
        return f"# 鉴权抓取（OpenAPI/YAML）\n\n> 来源：{final}\n\n```yaml\n{text[:180000]}\n```\n"
    body = re.sub(r"(?is)<script[^>]*>.*?</script>", " ", text)
    body = re.sub(r"(?is)<style[^>]*>.*?</style>", " ", body)
    body = re.sub(r"(?is)<[^>]+>", "\n", body)
    body = re.sub(r"\n{3,}", "\n\n", body).strip()
    return f"# 鉴权抓取\n\n> 来源：{final}\n\n{body[:180000]}\n"


def _fetch_one(
    opener: Any,
    url: str,
    *,
    env: dict[str, str],
    timeout_sec: float,
) -> dict[str, Any]:
    req = Request(url, headers=_request_headers(env), method="GET")
    try:
        with opener.open(req, timeout=timeout_sec) as resp:
            raw = resp.read(2 * 1024 * 1024)
            final = resp.geturl()
            ctype = resp.headers.get("Content-Type", "")
    except (HTTPError, URLError, TimeoutError, OSError) as exc:
        return {
            "ok": False,
            "url": url,
            "error": "crawl_failed",
            "detail": str(exc)[:300],
            "markdown": "",
        }
    text = raw.decode("utf-8", errors="replace")
    md = _html_or_json_to_md(text, final=final, ctype=ctype)
    return {
        "ok": True,
        "url": url,
        "final_url": final,
        "content_type": ctype,
        "raw_text": text,
        "markdown": md,
        "chars": len(md),
    }


def _is_site_root(url: str, base: str) -> bool:
    try:
        u = urlparse(url)
        b = urlparse(base if "://" in base else f"http://{base}")
    except Exception:  # noqa: BLE001
        return False
    if (u.hostname or "").lower() != (b.hostname or "").lower():
        return False
    if u.port != b.port and {u.port, b.port} - {None, 80, 443}:
        # 端口不一致且非默认
        if u.port != b.port:
            return False
    up = (u.path or "/").rstrip("/") or ""
    bp = (b.path or "/").rstrip("/") or ""
    return up == bp or up == ""


def _discover_doc_urls(base: str, seed_html_or_md: str) -> list[str]:
    """通用文档入口 + 种子页有价值链接。"""
    out: list[str] = []
    seen: set[str] = set()

    def add(u: str) -> None:
        u = (u or "").strip()
        if not u or u.startswith("#") or u.lower().startswith("javascript:"):
            return
        abs_u = urljoin(base.rstrip("/") + "/", u)
        key = abs_u.split("#", 1)[0]
        if key in seen:
            return
        seen.add(key)
        out.append(key)

    for path in _DOC_PATH_CANDIDATES:
        add(urljoin(base.rstrip("/") + "/", path.lstrip("/")))

    for m in _HREF_RE.finditer(seed_html_or_md or ""):
        href = (m.group(1) or m.group(2) or "").strip()
        if href and _VALUABLE_RE.search(href):
            add(href)
    return out


def fetch_authenticated_markdown(
    url: str,
    *,
    env: dict[str, str],
    timeout_sec: float = 45.0,
) -> dict[str, Any]:
    """
    功能：鉴权后抓取；站点根则扩抓文档入口并合并预览。
    返回：对齐 crawler 的 ok/markdown/engine 合同。
    """
    base = _base(env)
    target = (url or "").strip() or base
    if not target:
        return {
            "ok": False,
            "url": url,
            "markdown": "",
            "engine": _ENGINE,
            "error": "engine_missing",
            "detail": "无 BASE_URL 且无目标 URL",
        }
    try:
        opener, info = login_session(env, timeout_sec=min(timeout_sec, 30.0))
    except Exception as exc:  # noqa: BLE001
        return {
            "ok": False,
            "url": target,
            "markdown": "",
            "engine": _ENGINE,
            "error": "auth_failed",
            "detail": str(exc)[:300],
            "fetch_mode": "webapi_auth",
        }

    from app.features.projects.webapi_catalog import build_webapi_catalog

    parts: list[str] = []
    followed: list[str] = []
    catalog_payloads: list[dict[str, Any]] = []
    sess_md = _session_markdown(info)
    if sess_md:
        parts.append(sess_md)

    seed = _fetch_one(opener, target, env=env, timeout_sec=timeout_sec)
    if seed.get("ok") and len(str(seed.get("markdown") or "").strip()) >= 80:
        parts.append(str(seed["markdown"]))
    if seed.get("ok"):
        try:
            seed_data = json.loads(str(seed.get("raw_text") or ""))
        except json.JSONDecodeError:
            seed_data = None
        if isinstance(seed_data, dict):
            catalog_payloads.append(
                {
                    "title": "目标 URL",
                    "source": str(seed.get("final_url") or target),
                    "data": seed_data,
                }
            )

    # 配置驱动的文档抓取（各项目在 connect.env 声明 DOC_FETCH / DOC_PATHS）
    for sub in _fetch_configured(
        opener, base=base or target, env=env, timeout_sec=timeout_sec
    ):
        parts.append(str(sub.get("markdown") or ""))
        followed.append(str(sub.get("final_url") or sub.get("url") or ""))
        if sub.get("data") is not None:
            catalog_payloads.append(
                {
                    "title": str(sub.get("title") or ""),
                    "source": str(sub.get("source") or sub.get("final_url") or ""),
                    "data": sub.get("data"),
                }
            )

    rootish = _is_site_root(target, base) if base else False
    thin = len(str(seed.get("markdown") or "").strip()) < 120
    if rootish or thin or not seed.get("ok"):
        seed_blob = str(seed.get("raw_text") or seed.get("markdown") or "")
        tried = 0
        for doc_url in _discover_doc_urls(base or target, seed_blob):
            if doc_url.rstrip("/") == target.rstrip("/"):
                continue
            if tried >= 24 or len(followed) >= _MAX_DOC_PAGES:
                break
            tried += 1
            sub = _fetch_one(opener, doc_url, env=env, timeout_sec=timeout_sec)
            if not sub.get("ok"):
                continue
            md = str(sub.get("markdown") or "").strip()
            if len(md) < 80:
                continue
            parts.append(md)
            followed.append(str(sub.get("final_url") or doc_url))

    # 会话元数据单独不够算正文；需另有实质段落
    substantial = [
        p
        for p in parts
        if p.strip() and not p.lstrip().startswith("# 鉴权会话元数据")
    ]
    merged = "\n\n---\n\n".join(p for p in parts if p and p.strip())
    if sum(len(p) for p in substantial) < 80:
        detail = str(seed.get("detail") or "")
        hint = (
            "鉴权成功，但站点根无文档正文；请在 connect.env 配置 DOC_FETCH/DOC_PATHS "
            "指向 WebAPI 文档/元数据接口，或改预览为具体文档 URL"
        )
        if not seed.get("ok") and not substantial:
            return {
                "ok": False,
                "url": target,
                "markdown": merged[:200_000] if merged.strip() else "",
                "engine": _ENGINE,
                "error": seed.get("error") or "crawl_failed",
                "detail": detail or hint,
                "auth": True,
                "auth_info": {k: v for k, v in info.items() if k not in {"token", "session"}},
                "fetch_mode": "webapi_auth",
            }
        return {
            "ok": False,
            "url": target,
            "markdown": merged[:200_000] if merged.strip() else "",
            "engine": _ENGINE,
            "error": "thin_content",
            "detail": hint,
            "auth": True,
            "followed": followed,
            "fetch_mode": "webapi_auth",
        }

    catalog = build_webapi_catalog(catalog_payloads)
    return {
        "ok": True,
        "url": target,
        "final_url": str(
            seed.get("final_url") or (followed[0] if followed else target)
        ),
        "markdown": merged[:200_000],
        "chars": len(merged),
        "engine": _ENGINE,
        "auth": True,
        "auth_info": {k: v for k, v in info.items() if k not in {"token", "session"}},
        "followed": followed,
        "fetch_mode": "webapi_auth",
        "webapi_catalog": catalog,
    }

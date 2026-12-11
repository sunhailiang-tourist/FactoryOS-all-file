"""
ExploreBrief 白名单组装。

作用：仓库先验 → 摸路参考/对比期望；禁止整仓倾倒与密钥明文。
业务关联：FD-BU-UPSTREAM M-Brief · 策略 §4。
上游：工作台 / port.start。
下游：ExploreSpec · prior_compare。
关联文档：browser-use上游打通 FD-v1.0.2 §5。
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from adapters.browser_use.config import (
    default_max_steps,
    load_adapter_dotenv,
    project_override,
    site_login_config,
)
from adapters.browser_use.paths import normalize_leaf_dir

_SECRET_KEYS = frozenset(
    {
        "password",
        "api_key",
        "apikey",
        "api_key_pool",
        "secret",
        "token",
        "access_token",
        "OPENAI_API_KEY",
        "API_KEY",
        "BAK_API_KEY",
    }
)


def strip_secrets(obj: Any) -> Any:
    """
    功能：递归剥离密钥明文。

    业务含义：Job/trace/handoff/日志落盘前脱敏。
    """
    if isinstance(obj, dict):
        out: dict[str, Any] = {}
        for k, v in obj.items():
            if str(k).lower() in {s.lower() for s in _SECRET_KEYS} or str(k) in _SECRET_KEYS:
                continue
            out[k] = strip_secrets(v)
        return out
    if isinstance(obj, list):
        return [strip_secrets(x) for x in obj]
    return obj


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return raw if isinstance(raw, dict) else None


def _object_key(leaf_dir: Path) -> str | None:
    pack = _read_json(leaf_dir / "先验" / "印证包" / "v1.json")
    if pack:
        keys = pack.get("object_keys") if isinstance(pack.get("object_keys"), dict) else {}
        for cand in ("form_id", "object_key", "formId"):
            v = keys.get(cand) or pack.get(cand)
            if v:
                return str(v)
    return None


def _expect_from_prior(leaf_dir: Path) -> tuple[list[str], list[str]]:
    """从印证包/资源图抽 expect_intents / expect_controls（白名单截断）。"""
    intents: list[str] = []
    controls: list[str] = []
    pack = _read_json(leaf_dir / "先验" / "印证包" / "v1.json")
    crud_map = {
        "查看": "read",
        "查询": "read",
        "新增": "create",
        "保存": "create",
        "修改": "update",
        "编辑": "update",
        "删除": "delete",
    }
    if pack:
        openapi = pack.get("openapi") if isinstance(pack.get("openapi"), dict) else {}
        cands = openapi.get("candidates") if isinstance(openapi.get("candidates"), list) else []
        for c in cands:
            if not isinstance(c, dict):
                continue
            title = str(c.get("summary") or c.get("title") or "").strip()
            for zh, intent in crud_map.items():
                if zh in title and intent not in intents:
                    intents.append(intent)
    # 资源图包字段名（若有）；真源键含 field_allowlist（FD-BU-CFM WP0.5）
    rmap = _read_json(leaf_dir / "先验" / "资源图" / "v1" / "包.json")
    if rmap:
        for key in ("field_labels", "control_names", "fields", "field_allowlist"):
            arr = rmap.get(key)
            if isinstance(arr, list):
                for item in arr:
                    if isinstance(item, str) and item.strip():
                        controls.append(item.strip())
                    elif isinstance(item, dict):
                        lab = (
                            item.get("label")
                            or item.get("display")
                            or item.get("name")
                            or item.get("title")
                        )
                        if lab:
                            controls.append(str(lab).strip())
    # 去重保序后截断
    seen: set[str] = set()
    uniq: list[str] = []
    for c in controls:
        if c not in seen:
            seen.add(c)
            uniq.append(c)
    return intents[:8], uniq[:16]


def assemble_explore_brief(
    *,
    leaf_dir: str | Path,
    leaf_ref: dict[str, Any] | None = None,
    project_id: str | None = None,
) -> dict[str, Any]:
    """
    功能：组装 ExploreBrief（白名单）。

    业务含义：锁单叶导航 + 对比期望；缺项进 gaps。
    返回：Brief dict（无密钥明文）。
    """
    load_adapter_dotenv()
    leaf = normalize_leaf_dir(leaf_dir)
    ref = dict(leaf_ref or {})
    pid = str(project_id or ref.get("project_id") or "").strip() or None
    override = project_override(pid)
    site = site_login_config()
    gaps: list[str] = []

    if not ref.get("artifact_root"):
        ref["artifact_root"] = str(leaf)
    for k in ("project_name", "module_name", "function_name"):
        if not ref.get(k):
            gaps.append(f"missing_leaf_ref.{k}")

    start_url = (
        str(override.get("start_url") or "").strip()
        or str(site.get("start_url") or "").strip()
        or (os.environ.get("ARW_BROWSER_EXPLORE_START_URL") or "").strip()
    )
    if not start_url:
        gaps.append("missing_start_url")

    domains: list[str] = []
    if start_url:
        host = (urlparse(start_url).hostname or "").strip()
        if host:
            domains = [host]

    cred_ref = (os.environ.get("ARW_BU_CREDENTIALS_REF") or "adapter_dotenv_site_login").strip()
    hints: list[str] = []
    if ref.get("module_name"):
        hints.append(f"模块：{ref['module_name']}")
    if ref.get("function_name"):
        hints.append(f"功能：{ref['function_name']}")
    obj_key = _object_key(leaf)
    if obj_key:
        hints.append(f"object_key={obj_key}")
    else:
        gaps.append("missing_object_key")

    expect_intents, expect_controls = _expect_from_prior(leaf)
    if not expect_intents:
        gaps.append("missing_expect_intents")
    if not expect_controls:
        gaps.append("missing_expect_controls")

    brief = {
        "schema_version": "bu.explore_brief.v1",
        "leaf_ref": ref,
        "start_url": start_url or None,
        "allowed_domains": domains,
        "credentials_ref": cred_ref,
        "hints": hints[:12],
        "expect_intents": expect_intents,
        "expect_controls": expect_controls,
        "policy": {
            "phases": ["enter", "enumerate", "crud"],
            "max_steps": int(override.get("max_steps") or default_max_steps()),
            "allow_mutations": True,
        },
        "compare_enabled": True,
        "gaps": gaps,
    }
    return strip_secrets(brief)


def brief_to_explore_spec(brief: dict[str, Any]) -> dict[str, Any]:
    """
    功能：Brief → Port.start 用 ExploreSpec（无 password 明文）。

    业务含义：运行时凭 credentials_ref 由 merge_explore_spec/site 注入内存凭据，
    但落盘前须再 strip_secrets。
    """
    return {
        "leaf_ref": dict(brief.get("leaf_ref") or {}),
        "target": {
            "start_url": brief.get("start_url"),
            "allowed_domains": list(brief.get("allowed_domains") or []),
            "hints": list(brief.get("hints") or []),
            "credentials_ref": brief.get("credentials_ref"),
        },
        "policy": dict(brief.get("policy") or {}),
        "expect_intents": list(brief.get("expect_intents") or []),
        "expect_controls": list(brief.get("expect_controls") or []),
        "compare_enabled": bool(brief.get("compare_enabled", True)),
    }

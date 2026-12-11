# -*- coding: utf-8 -*-
"""
Form 并列操作单元适配器（R5 可执行）。

作用：有证据则落可执行包；空操作 noop；无证据 unit_blocked。
业务关联：架构落地-优化步骤-真逆向R5全量可执行一步到位.md。
上游：registry.run_unit_pipeline；下游：R5/units/<op>/。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.features.projects.unit_adapters.types import (
    UnitCodegenContext,
    UnitGenerateResult,
    UnitVerifyResult,
)
from app.features.projects.unit_evidence import is_noop_title


def _write(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(obj, (dict, list)):
        path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        path.write_text(str(obj), encoding="utf-8")


def _binding(unit: dict[str, Any]) -> dict[str, Any] | None:
    ev = unit.get("evidence") if isinstance(unit.get("evidence"), dict) else {}
    b = ev.get("api_binding") if isinstance(ev, dict) else None
    return b if isinstance(b, dict) else None


def _gold_count(unit: dict[str, Any]) -> int:
    ev = unit.get("evidence") if isinstance(unit.get("evidence"), dict) else {}
    try:
        return int(ev.get("gold_samples") or 0)
    except (TypeError, ValueError):
        return 0


class FormOperationAdapter:
    """并列 FormOperation 可执行适配器。"""

    kind = "form_operation"

    def generate(self, unit: dict[str, Any], ctx: UnitCodegenContext) -> UnitGenerateResult:
        uid = str(unit.get("unit_id") or "")
        oid = str(unit.get("op_id") or "op")
        title = str(unit.get("title") or oid)
        rel = str(unit.get("package_rel") or f"R5/units/{oid}/")
        dest = ctx.leaf_dir / rel
        dest.mkdir(parents=True, exist_ok=True)
        reasons: list[str] = []
        bind = _binding(unit)
        noop = bool(unit.get("noop_allowed")) or is_noop_title(title) or (
            isinstance(bind, dict) and bind.get("mode") == "noop"
        )

        if noop:
            mode = "noop"
            _write(
                dest / "README.md",
                f"# {title}\n\n空操作单元：execute 恒返回 ok（证据声明 noop）。\n",
            )
            _write(
                dest / "manifest.json",
                {
                    "schema": "arw.unit_package.v1",
                    "kind": "form_operation",
                    "op_id": oid,
                    "title": title,
                    "form_id": ctx.form_id,
                    "capability_id": ctx.capability_id,
                    "mode": mode,
                    "executable": True,
                },
            )
            _write(
                dest / "register.json",
                {
                    "unit_id": uid,
                    "kind": "form_operation",
                    "op_id": oid,
                    "status": "unit_verified",
                    "mode": mode,
                    "entry": "index:run",
                },
            )
            _write(
                dest / "execute.py",
                '''# -*- coding: utf-8 -*-
"""空操作单元：不发请求，恒 ok。"""
from __future__ import annotations


def execute(**kwargs):
    """功能：空操作；业务含义：UI 声明无副作用。"""
    return {"ok": True, "mode": "noop", "result": None}
''',
            )
            _write(
                dest / "index.py",
                '''# -*- coding: utf-8 -*-
"""入口：register.entry → run。"""
from __future__ import annotations
from execute import execute as run


def self_check():
    """功能：冒烟；下游 CI/叶闸。"""
    out = run()
    return bool(out.get("ok"))
''',
            )
            unit["status"] = "unit_verified"
            unit["risk_class"] = "R0_noop"
            unit["reasons"] = []
            ev = dict(unit.get("evidence") or {})
            ev["api_binding"] = {"mode": "noop", "path": None}
            ev["gold_samples"] = max(_gold_count(unit), 1)
            unit["evidence"] = ev
            _write(dest / "status.json", {"status": "unit_verified", "reasons": [], "mode": mode})
            return UnitGenerateResult(
                unit_id=uid,
                ok=True,
                status="unit_verified",
                package_dir=dest,
                reasons=[],
                detail={"package_rel": rel, "mode": mode},
            )

        if not bind or not bind.get("mode"):
            reasons.append("api_binding_missing")
        if _gold_count(unit) < 1 and not (bind and bind.get("recorded_response") is not None):
            reasons.append("gold_missing")

        if reasons:
            unit["status"] = "unit_blocked"
            unit["reasons"] = reasons
            _write(
                dest / "README.md",
                f"# {title}\n\n**unit_blocked**：{', '.join(reasons)}\n\n"
                "补齐 R1/unit_bindings.json 或 HAR 命中后重跑 R5。\n",
            )
            _write(
                dest / "register.json",
                {"unit_id": uid, "kind": "form_operation", "op_id": oid, "status": "unit_blocked"},
            )
            _write(
                dest / "status.json",
                {"status": "unit_blocked", "reasons": reasons, "op_id": oid},
            )
            return UnitGenerateResult(
                unit_id=uid,
                ok=False,
                status="unit_blocked",
                package_dir=dest,
                reasons=reasons,
                detail={"package_rel": rel},
            )

        mode = str(bind.get("mode") or "local_replay")
        path = bind.get("path")
        method = str(bind.get("method") or "POST")
        recorded = bind.get("recorded_response")
        _write(
            dest / "README.md",
            f"# {title}\n\nmode=`{mode}` · path=`{path}`\n\n"
            "入口：`python execute.py` 或 `from execute import execute`。\n",
        )
        _write(
            dest / "manifest.json",
            {
                "schema": "arw.unit_package.v1",
                "kind": "form_operation",
                "op_id": oid,
                "title": title,
                "form_id": ctx.form_id,
                "capability_id": ctx.capability_id,
                "mode": mode,
                "method": method,
                "path": path,
                "executable": True,
            },
        )
        _write(
            dest / "binding.json",
            {"api_binding": bind, "gold_samples": _gold_count(unit)},
        )
        if mode == "local_replay":
            body = json.dumps(recorded if recorded is not None else {"ok": True}, ensure_ascii=False)
            py = f'''# -*- coding: utf-8 -*-
"""并列操作 · local_replay：回放已记录响应。"""
from __future__ import annotations
import json

_RECORDED = json.loads({body!r})


def execute(**kwargs):
    """功能：本地回放；不发网。"""
    return {{"ok": True, "mode": "local_replay", "result": _RECORDED}}
'''
        elif mode == "http_session":
            py = f'''# -*- coding: utf-8 -*-
"""并列操作 · http_session：需有效会话。"""
from __future__ import annotations
import json
import urllib.request

METHOD = {method!r}
PATH = {path!r}


def execute(*, base_url: str = "", headers: dict | None = None, body: dict | None = None, **kwargs):
    """功能：HTTP 调用绑定 path；缺 base_url 则失败。"""
    if not base_url or not PATH:
        return {{"ok": False, "mode": "http_session", "error": "base_url_or_path_missing"}}
    url = base_url.rstrip("/") + PATH
    data = json.dumps(body or {{}}).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=METHOD)
    for k, v in (headers or {{}}).items():
        req.add_header(str(k), str(v))
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                parsed = {{"raw": raw}}
            return {{"ok": True, "mode": "http_session", "status": resp.status, "result": parsed}}
    except Exception as exc:  # noqa: BLE001 — 单元边界返回错误字典
        return {{"ok": False, "mode": "http_session", "error": str(exc)}}
'''
        else:
            reasons = [f"unsupported_mode:{mode}"]
            unit["status"] = "unit_blocked"
            unit["reasons"] = reasons
            _write(dest / "status.json", {"status": "unit_blocked", "reasons": reasons})
            _write(
                dest / "register.json",
                {"unit_id": uid, "kind": "form_operation", "op_id": oid, "status": "unit_blocked"},
            )
            return UnitGenerateResult(
                unit_id=uid,
                ok=False,
                status="unit_blocked",
                package_dir=dest,
                reasons=reasons,
                detail={"package_rel": rel},
            )

        _write(dest / "execute.py", py)
        _write(
            dest / "index.py",
            '''# -*- coding: utf-8 -*-
"""入口：register.entry → run。"""
from __future__ import annotations
from execute import execute as run


def self_check():
    """功能：冒烟；下游 CI/叶闸。"""
    out = run()
    return bool(out.get("ok"))
''',
        )
        _write(
            dest / "register.json",
            {
                "unit_id": uid,
                "kind": "form_operation",
                "op_id": oid,
                "status": "unit_verified",
                "mode": mode,
                "entry": "index:run",
            },
        )
        unit["status"] = "unit_verified"
        unit["risk_class"] = "R1_bound"
        unit["reasons"] = []
        _write(dest / "status.json", {"status": "unit_verified", "reasons": [], "mode": mode})
        return UnitGenerateResult(
            unit_id=uid,
            ok=True,
            status="unit_verified",
            package_dir=dest,
            reasons=[],
            detail={"package_rel": rel, "mode": mode},
        )

    def verify(self, unit: dict[str, Any], ctx: UnitCodegenContext) -> UnitVerifyResult:
        uid = str(unit.get("unit_id") or "")
        rel = str(unit.get("package_rel") or "")
        dest = ctx.leaf_dir / rel if rel else None
        if dest and (dest / "execute.py").is_file() and str(unit.get("status")) == "unit_verified":
            return UnitVerifyResult(unit_id=uid, ok=True, status="unit_verified", reasons=[])
        if str(unit.get("status")) == "unit_blocked":
            return UnitVerifyResult(
                unit_id=uid,
                ok=False,
                status="unit_blocked",
                reasons=list(unit.get("reasons") or ["unit_blocked"]),
            )
        return UnitVerifyResult(
            unit_id=uid,
            ok=False,
            status="unit_blocked",
            reasons=["execute_missing"],
        )


__all__ = ["FormOperationAdapter"]

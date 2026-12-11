"""
ReaPort 真适配。

作用：从 HAR（REA 主粮）或 rea CLI 产出行为证据摘要；不可达 → 显式失败码。
禁止：无 HAR/无 CLI 时静默成功。
关联：架构 P3 · GWT#5 · v1.2 §7。
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path
from typing import Any

from adapters.rea.capture_scenario import (
    capture_form_scenario,
    decode_kingdee_ap_value,
    materialize_har_for_rea,
    normalize_har_document,
    probe_rea_local,
)
from adapters.rea.local_config import (
    ensure_rea_local_autodiscover,
    load_rea_local,
    resolve_rea_bin,
    save_rea_local,
)
from app.platform.errors import ArwError
from app.platform.workspace import evidence_dir

# 资料根 REA 主粮
_REA_ROOT = Path(__file__).resolve().parents[4] / "05-证据与试金石" / "REA主粮"

from adapters.rea.web_orchestrate import run_web_rea_orchestrate
from adapters.rea.web_rea_config import (
    is_web_rea_enabled,
    resolve_web_rea_tiers,
    save_project_web_rea_settings,
)

__all__ = [
    "capture_form_scenario",
    "confirm_har_with_rea",
    "enrich_auto_gold_rows_from_har",
    "ensure_chain_pack",
    "ensure_rea_local_autodiscover",
    "extract_gold_rows_from_har",
    "find_har_for_form_id",
    "is_web_rea_enabled",
    "load_rea_local",
    "materialize_har_for_rea",
    "normalize_har_document",
    "observe_har_calls",
    "probe_rea_local",
    "rea_material_root",
    "resolve_rea_bin",
    "resolve_web_rea_tiers",
    "run_web_rea_orchestrate",
    "save_project_web_rea_settings",
    "save_rea_local",
    "collect_behavior",
]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def _find_har(explicit: str | None = None) -> Path | None:
    if explicit:
        p = Path(explicit)
        return p if p.is_file() else None
    har_dir = _REA_ROOT / "har"
    if not har_dir.is_dir():
        return None
    hars = sorted(har_dir.glob("*.har"))
    return hars[0] if hars else None


def _parse_har(har_path: Path) -> dict[str, Any]:
    """从真实 HAR 抽取请求摘要（非空）。"""
    raw = json.loads(har_path.read_text(encoding="utf-8"))
    entries = raw.get("log", {}).get("entries") or []
    urls: list[str] = []
    methods: dict[str, int] = {}
    for e in entries[:500]:
        req = e.get("request") or {}
        method = (req.get("method") or "?").upper()
        methods[method] = methods.get(method, 0) + 1
        u = req.get("url") or ""
        if u and u not in urls:
            urls.append(u)
    if not entries:
        raise ArwError("ARW_UPSTREAM_TIMEOUT", f"HAR 无 entries: {har_path}")
    return {
        "har": str(har_path),
        "entry_count": len(entries),
        "methods": methods,
        "sample_urls": urls[:30],
    }


def rea_material_root() -> Path:
    """REA 主粮目录。测试可设 ARW_REA_ROOT 指到临时目录。"""
    override = os.environ.get("ARW_REA_ROOT", "").strip()
    if override:
        return Path(override)
    return _REA_ROOT


def _safe_rel(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def load_chain_pack(verb: str) -> dict[str, Any] | None:
    """
    按动词读取这一条闭环的材料清单。

    没有 `<verb>.chain.json` 就返回 None。
    """
    name = (verb or "").strip()
    if not name:
        return None
    path = rea_material_root() / f"{name}.chain.json"
    if not path.is_file():
        return None
    loaded = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict):
        return None
    root = rea_material_root().resolve()
    har_rel = str(loaded.get("har") or "").strip()
    gold_rel = str(loaded.get("gold") or "").strip()
    if not har_rel or not gold_rel:
        return None
    har_path = (root / har_rel).resolve()
    gold_path = (root / gold_rel).resolve()
    if not har_path.is_file() or not gold_path.is_file():
        return None
    if not har_path.is_relative_to(root) or not gold_path.is_relative_to(root):
        return None
    banned = [str(item).strip() for item in (loaded.get("banned_form_ids") or []) if str(item).strip()]
    return {
        "verb": name,
        "har": har_path,
        "gold": gold_path,
        "banned_form_ids": banned,
        "auto_bound": bool(loaded.get("auto_bound")),
    }


def find_har_for_form_id(form_id: str) -> Path | None:
    """在主粮 har/ 里找请求体含本 FormId 的录包。只认这一条 FormId，不盲绑别的功能。"""
    fid = (form_id or "").strip()
    if not fid:
        return None
    har_dir = rea_material_root() / "har"
    if not har_dir.is_dir():
        return None
    hits: list[Path] = []
    for har in sorted(har_dir.glob("*.har")):
        try:
            chunk = har.read_text(encoding="utf-8", errors="ignore")[:400_000]
        except OSError:
            continue
        # 明文或转义后的 FormId 都算；大小写不敏感（节点 BD_OPERATOR vs 流量 BD_Operator）
        if fid.casefold() in chunk.casefold() and ("FormId" in chunk or "formid" in chunk.lower()):
            hits.append(har)
    if not hits:
        return None
    # 优先带 FieldKeys 的录包
    for har in hits:
        try:
            text = har.read_text(encoding="utf-8", errors="ignore")[:400_000]
        except OSError:
            continue
        if "FieldKeys" in text:
            return har
    return hits[0]


def find_gold_for_form_id(form_id: str) -> Path | None:
    """在 captures/ 里找 formId 字段等于本 FormId 的黄金对照。"""
    fid = (form_id or "").strip()
    if not fid:
        return None
    cap = rea_material_root() / "captures"
    if not cap.is_dir():
        return None
    for path in sorted(cap.rglob("*.json")):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(raw, dict) and str(raw.get("formId") or "").strip() == fid:
            if str(raw.get("endpoint") or "").strip() and str(raw.get("fieldKeys") or "").strip():
                return path
    return None


def _decode_har_response_payload(resp_text: str) -> Any | None:
    """
    解析 HAR 响应正文：明文 JSON → 金蝶 gzip/Base64 后再 JSON。

    解不出返回 None（不编造）。
    """
    text = (resp_text or "").strip()
    if not text:
        return None
    for candidate in (text, text.strip('"')):
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            pass
        try:
            return json.loads(json.loads(candidate))
        except (json.JSONDecodeError, TypeError):
            pass
        plain = decode_kingdee_ap_value(candidate)
        if not plain:
            continue
        try:
            return json.loads(plain)
        except json.JSONDecodeError:
            try:
                return json.loads(json.loads(plain))
            except (json.JSONDecodeError, TypeError):
                continue
    return None


def _table_rows_from_json_value(value: Any, *, depth: int = 0) -> list[Any]:
    """
    从金蝶响应 JSON 里抽出「表格式」行（二维数组或对象列表）。

    禁止臆造：解析不到就返回空。深度有限，避免把整棵表单元数据当业务行。
    """
    if depth > 8 or value is None:
        return []
    if isinstance(value, list):
        if not value:
            return []
        if all(isinstance(x, list) for x in value):
            return [x for x in value if x]
        if all(isinstance(x, dict) for x in value):
            # 动作包 / 控件状态包：只往里挖业务行，不把外壳当样例
            if any(
                ("actionname" in x)
                or ("params" in x)
                or (isinstance(x.get("data"), dict) and "rows" in (x.get("data") or {}))
                for x in value
                if isinstance(x, dict)
            ):
                nested: list[Any] = []
                for item in value:
                    nested.extend(_table_rows_from_json_value(item, depth=depth + 1))
                return nested
            return [x for x in value if isinstance(x, dict) and x]
        # 混合：标量行列表 + UI dict 同阵 → 原样交出，由 extract 净化过滤
        if any(isinstance(x, list) for x in value) or any(isinstance(x, dict) for x in value):
            mixed = [x for x in value if isinstance(x, (list, dict)) and x]
            if mixed:
                return mixed
        for item in value:
            found = _table_rows_from_json_value(item, depth=depth + 1)
            if found:
                return found
        return []
    if isinstance(value, dict):
        # 分录控件：有 data.rows 键就以它为准（空列表也算「无业务行」，禁止把控件状态当样例）
        data = value.get("data")
        if isinstance(data, dict) and "rows" in data and isinstance(data.get("rows"), list):
            return [r for r in (data.get("rows") or []) if r]
        for key in (
            "Result",
            "NeedReturnData",
            "Rows",
            "Row",
            "ResponseData",
            "BillData",
            "params",
        ):
            if key in value:
                found = _table_rows_from_json_value(value.get(key), depth=depth + 1)
                if found:
                    return found
        # 普通 data 再挖（无 rows 键时）
        if "data" in value and not (isinstance(data, dict) and "rows" in data):
            found = _table_rows_from_json_value(value.get("data"), depth=depth + 1)
            if found:
                return found
        inner = value.get("Result")
        if isinstance(inner, dict):
            for key in ("Result", "NeedReturnData", "Rows", "ResponseData"):
                if key in inner:
                    found = _table_rows_from_json_value(inner.get(key), depth=depth + 1)
                    if found:
                        return found
    return []


def _is_usable_gold_raw(row: Any, *, field_keys: str = "") -> bool:
    """
    功能：判断 HAR 抽出的一行是否可作为黄金 raw（标量列表）。
    业务含义：拒 UI dict/嵌套对象入金样池；不拒 HAR、不写死 FormId。
    上游：extract_gold_rows_from_har。下游：samples / enrich。
    """
    if not isinstance(row, list) or not row:
        return False
    if not all(isinstance(x, (str, int, float, bool, type(None))) for x in row):
        return False
    keys = (field_keys or "").strip()
    if keys:
        n_keys = len([p for p in keys.replace("，", ",").split(",") if p.strip()])
        if n_keys and len(row) != n_keys:
            return False
    return True


def extract_gold_rows_from_har(har_path: Path, *, form_id: str, field_keys: str = "") -> list[dict[str, Any]]:
    """
    从 HAR 响应正文抽出黄金样例行（真实回包，不编造）。

    上游：CDP 取证写入 response.content.text（可 gzip）。下游：auto gold.rows / Job samples。
    净化：只保留可按 FieldKeys 收成行的标量列表；上限 20 在过滤之后计数。
    """
    fid = (form_id or "").strip()
    if not fid:
        return []
    try:
        raw = json.loads(Path(har_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    keys = (field_keys or "").strip()
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for entry in (raw.get("log") or {}).get("entries") or []:
        request = entry.get("request") or {}
        req_text = str(((request.get("postData") or {}).get("text")) or "")
        url = str(request.get("url") or "")
        if fid not in req_text and fid not in url:
            continue
        resp_text = str((((entry.get("response") or {}).get("content") or {}).get("text")) or "")
        payload = _decode_har_response_payload(resp_text)
        if payload is None:
            continue
        for row in _table_rows_from_json_value(payload):
            if not _is_usable_gold_raw(row, field_keys=keys):
                continue
            stamp = json.dumps(row, ensure_ascii=False, sort_keys=True, default=str)
            if stamp in seen:
                continue
            seen.add(stamp)
            item: dict[str, Any] = {
                "raw": row,
                "source": "har_response",
                "formId": fid,
            }
            if keys:
                item["fieldKeys"] = keys
            out.append(item)
            if len(out) >= 20:
                return out
    return out


def gold_from_har_observation(har_path: Path, form_id: str) -> dict[str, Any] | None:
    """
    没有现成黄金对照时，从本 FormId 的 HAR 抽出 endpoint + fieldKeys，
    并在响应正文里有表格式结果时写入 rows（真实回包；不足 3 条仍空/偏少，不编造）。
    """
    observed = observe_har_calls(har_path)
    if form_id not in (observed.get("form_ids") or []):
        return None
    endpoint = ""
    field_keys = ""
    raw = json.loads(har_path.read_text(encoding="utf-8"))
    for entry in (raw.get("log") or {}).get("entries") or []:
        request = entry.get("request") or {}
        url = str(request.get("url") or "")
        text = str(((request.get("postData") or {}).get("text")) or "")
        if not text or form_id not in text:
            continue
        try:
            body = json.loads(text)
        except json.JSONDecodeError:
            continue
        payloads = [body]
        if isinstance(body.get("data"), dict):
            payloads.append(body["data"])
        for payload in payloads:
            if not isinstance(payload, dict):
                continue
            if str(payload.get("FormId") or "").strip() != form_id:
                continue
            keys = str(payload.get("FieldKeys") or "").strip()
            if keys and url:
                endpoint = url
                field_keys = keys
                break
        if field_keys:
            break
    if not endpoint or not field_keys:
        keys_list = list(observed.get("field_keys") or [])
        if keys_list and (observed.get("endpoints") or []):
            endpoint = str((observed.get("endpoints") or [])[0])
            field_keys = keys_list[0]
    if not endpoint or not field_keys:
        return None
    # 端点存相对特征：保留路径，便于 URL 子串匹配
    try:
        from urllib.parse import urlparse

        path = urlparse(endpoint).path or endpoint
    except Exception:
        path = endpoint
    rows = extract_gold_rows_from_har(har_path, form_id=form_id, field_keys=field_keys)
    return {
        "formId": form_id,
        "endpoint": path,
        "fieldKeys": field_keys,
        "rows": rows,
        "source": "auto_from_har_response" if rows else "auto_from_har",
        "har": str(har_path),
    }


def enrich_auto_gold_rows_from_har(
    gold_path: Path,
    har_path: Path,
    *,
    form_id: str,
) -> dict[str, Any] | None:
    """
    已有 auto 黄金但 rows 不足时，用最新 HAR 响应回填（只增真实行，不降门禁）。

    返回更新后的 gold dict；无法读/非本 FormId 则 None。
    """
    path = Path(gold_path)
    if not path.is_file():
        return None
    try:
        gold = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(gold, dict):
        return None
    if str(gold.get("formId") or "").strip() != (form_id or "").strip():
        return None
    existing = gold.get("rows") if isinstance(gold.get("rows"), list) else []
    if len(existing) >= 3:
        return gold
    fresh = extract_gold_rows_from_har(
        har_path,
        form_id=form_id,
        field_keys=str(gold.get("fieldKeys") or ""),
    )
    if not fresh:
        return gold
    # 合并去重
    seen = {json.dumps(r, ensure_ascii=False, sort_keys=True, default=str) for r in existing}
    merged = list(existing)
    for row in fresh:
        stamp = json.dumps(row, ensure_ascii=False, sort_keys=True, default=str)
        if stamp in seen:
            continue
        seen.add(stamp)
        merged.append(row)
    gold["rows"] = merged
    if merged:
        gold["source"] = "auto_from_har_response"
    gold["har"] = str(har_path)
    path.write_text(json.dumps(gold, ensure_ascii=False, indent=2), encoding="utf-8")
    return gold


def ensure_chain_pack(
    verb: str,
    *,
    form_id: str,
    banned_form_ids: list[str] | None = None,
) -> dict[str, Any] | None:
    """
    自动保证本条有清单：已有则读；没有则按 FormId 在主粮里绑定 HAR/黄金并写回 `{verb}.chain.json`。

    人不手建清单文件。主粮里没有本 FormId 的录包时返回 None。
    已有清单时：若 auto 黄金 rows 不足 3，用最新 HAR 响应回填真实行（不编造）。
    """
    existing = load_chain_pack(verb)
    if existing is not None:
        gold_path = existing.get("gold")
        har_path = existing.get("har")
        if isinstance(gold_path, Path) and isinstance(har_path, Path):
            enrich_auto_gold_rows_from_har(gold_path, har_path, form_id=form_id)
        return load_chain_pack(verb)
    name = (verb or "").strip()
    fid = (form_id or "").strip()
    if not name or not fid:
        return None
    root = rea_material_root()
    har = find_har_for_form_id(fid)
    if har is None:
        return None
    gold = find_gold_for_form_id(fid)
    auto_gold = False
    if gold is None:
        draft = gold_from_har_observation(har, fid)
        if draft is None:
            return None
        auto_dir = root / "captures" / "auto"
        auto_dir.mkdir(parents=True, exist_ok=True)
        gold = auto_dir / f"{name}.gold.json"
        gold.write_text(json.dumps(draft, ensure_ascii=False, indent=2), encoding="utf-8")
        auto_gold = True
    else:
        enrich_auto_gold_rows_from_har(gold, har, form_id=fid)
    banned = [str(x).strip() for x in (banned_form_ids or []) if str(x).strip()]
    chain = {
        "verb": name,
        "har": _safe_rel(har, root),
        "gold": _safe_rel(gold, root),
        "banned_form_ids": banned,
        "auto_bound": True,
        "auto_gold_from_har": auto_gold,
    }
    chain_path = root / f"{name}.chain.json"
    chain_path.write_text(json.dumps(chain, ensure_ascii=False, indent=2), encoding="utf-8")
    return load_chain_pack(verb)


def observe_har_calls(har_path: Path) -> dict[str, Any]:
    """
    从指定 HAR 的请求体里取出端点、FormId 和 FieldKeys。

    这只是把录包读成结构化观察，不算 REA 已确认，也不能单独写成执行策略。
    """
    raw = json.loads(har_path.read_text(encoding="utf-8"))
    entries = (raw.get("log") or {}).get("entries") or []
    form_ids: list[str] = []
    field_keys: list[str] = []
    endpoints: list[str] = []
    for entry in entries[:500]:
        request = entry.get("request") or {}
        url = str(request.get("url") or "")
        if url and url not in endpoints:
            endpoints.append(url)
        text = str(((request.get("postData") or {}).get("text")) or "")
        if not text:
            continue
        try:
            body = json.loads(text)
        except json.JSONDecodeError:
            continue
        payloads = [body]
        data = body.get("data") if isinstance(body, dict) else None
        if isinstance(data, dict):
            payloads.append(data)
        for payload in payloads:
            if not isinstance(payload, dict):
                continue
            form_id = str(payload.get("FormId") or "").strip()
            if form_id and form_id not in form_ids:
                form_ids.append(form_id)
            keys = str(payload.get("FieldKeys") or "").strip()
            if keys and keys not in field_keys:
                field_keys.append(keys)
    return {
        "har": str(har_path),
        "form_ids": form_ids,
        "field_keys": field_keys,
        "endpoints": endpoints,
    }


def _rea_inspect_head(text: str) -> dict[str, Any] | None:
    """功能：解析 REA inspect 首行 JSON 信封；非 JSON 返回 None。"""
    blob = (text or "").strip()
    if not blob:
        return None
    try:
        head = json.loads(blob.split("\n", 1)[0])
    except json.JSONDecodeError:
        return None
    return head if isinstance(head, dict) else None


def _rea_env_unavailable_detail(head: dict[str, Any] | None, text: str) -> str | None:
    """
    功能：识别 REA 本机环境故障（非录包内容问题）。

    业务含义：cleanup_incomplete / 进程表 EPERM 等是执行环境限制，
    不得当成「录包 FormId/端点未通过」卡死黄金门禁。
    """
    blob = (text or "").lower()
    code = str((head or {}).get("code") or "")
    if code == "cleanup_incomplete":
        return "cleanup_incomplete"
    diag = ""
    details = (head or {}).get("details") if isinstance(head, dict) else None
    if isinstance(details, dict):
        diagnostics = details.get("diagnostics")
        if isinstance(diagnostics, dict):
            diag = str(diagnostics.get("reason") or "")
        elif isinstance(details.get("reason"), str):
            diag = str(details.get("reason") or "")
    joined = f"{code} {diag} {blob}"
    if "spawn eperm" in joined or "process table could not be inspected" in joined:
        return (diag or code or "process_table_eperm")[:200]
    if "eperm" in joined and ("cleanup" in joined or "process" in joined):
        return (diag or code or "eperm")[:200]
    return None


def _rea_inspect_payload_ok(text: str, *, form_id: str, endpoint_marker: str) -> bool:
    """
    判定 REA inspect 输出是否构成确认。

    失败信封（code/category）即使 exit 0 也不算；须同时命中 FormId 与端点标记。
    """
    blob = (text or "").strip()
    if not blob or not form_id or not endpoint_marker:
        return False
    if form_id not in blob or endpoint_marker not in blob:
        return False
    head = _rea_inspect_head(blob)
    if isinstance(head, dict) and head.get("code") and head.get("category"):
        return False
    return True


def confirm_har_with_rea(har_path: Path, *, form_id: str, endpoint_marker: str) -> dict[str, Any]:
    """
    调用 rea 检查这一份 HAR。本机没有 rea，或输出里没有约定的 FormId 和端点，都不算确认。

    落盘缺 HAR 1.2 必填字段时先规范化再检，避免 REA schema 拒收造成假「未确认」。
    环境清理/EPERM 等返回 rea_env_unavailable（软跳过），与内容未匹配区分。
    不执行 rea --help。证据采集接口 collect_behavior 仍保持原样，避免连带改掉别的证据 Job。
    """
    rea_bin = resolve_rea_bin()
    if not rea_bin:
        return {"confirmed": False, "reason": "rea_cli_absent"}
    try:
        ready = materialize_har_for_rea(Path(har_path))
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        return {"confirmed": False, "reason": "rea_inspect_failed", "detail": f"har_normalize:{type(exc).__name__}"}
    try:
        proc = subprocess.run(
            [rea_bin, "inspect-web-network-capture", str(ready), "har", "--json"],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"confirmed": False, "reason": "rea_inspect_failed", "detail": type(exc).__name__}
    text = f"{proc.stdout or ''}\n{proc.stderr or ''}"
    head = _rea_inspect_head(proc.stdout or text)
    env_detail = _rea_env_unavailable_detail(head, text)
    if env_detail:
        return {
            "confirmed": False,
            "reason": "rea_env_unavailable",
            "detail": env_detail[:300],
            "har_ready": str(ready),
        }
    if proc.returncode != 0:
        detail = f"exit:{proc.returncode}"
        if isinstance(head, dict) and head.get("code"):
            detail = str(head.get("code"))
        return {"confirmed": False, "reason": "rea_not_confirmed", "detail": detail[:300]}
    if not _rea_inspect_payload_ok(text, form_id=form_id, endpoint_marker=endpoint_marker):
        detail = "rea_not_confirmed"
        if isinstance(head, dict) and head.get("code"):
            detail = str(head.get("code"))
            issues = (head.get("details") or {}).get("issues") if isinstance(head.get("details"), dict) else None
            if issues:
                detail = f"{detail}:{issues[0].get('message') if isinstance(issues[0], dict) else issues[0]}"
        return {"confirmed": False, "reason": "rea_not_confirmed", "detail": detail[:300]}
    return {"confirmed": True, "reason": "", "har_ready": str(ready)}


def collect_behavior(
    evidence_id: str,
    *,
    har_path: str | None = None,
) -> dict[str, Any]:
    """
    采集行为证据。

    优先：rea CLI（doctor/分析）；始终要求有 HAR 或 CLI 可用。
    """
    out_dir = evidence_dir(evidence_id)
    har = _find_har(har_path)
    rea_bin = resolve_rea_bin()
    summary: dict[str, Any] = {"adapter": "rea"}

    if not har and not rea_bin:
        raise ArwError(
            "ARW_UPSTREAM_TIMEOUT",
            "REA 不可达：未找到 HAR（05-证据与试金石/REA主粮/har/*.har）且无 rea CLI",
        )

    if har:
        parsed = _parse_har(har)
        art = out_dir / "har_summary.json"
        art.write_text(json.dumps(parsed, ensure_ascii=False, indent=2), encoding="utf-8")
        summary.update(
            {
                "engine": "har_parse",
                "entry_count": parsed["entry_count"],
                "artifact": art.name,
                "bytes": art.stat().st_size,
            }
        )
    if rea_bin:
        try:
            proc = subprocess.run(
                [rea_bin, "--help"],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            (out_dir / "rea_cli.txt").write_text(
                (proc.stdout or "")[:4000] + "\n" + (proc.stderr or "")[:1000],
                encoding="utf-8",
            )
            summary["rea_cli"] = rea_bin
            summary["engine"] = summary.get("engine", "cli") + "+cli"
        except Exception as exc:
            # CLI 失败但已有 HAR 摘要 → 仍算非空成功；仅 CLI 则失败
            if "bytes" not in summary:
                raise ArwError("ARW_UPSTREAM_TIMEOUT", f"rea CLI 失败: {exc}") from exc

    if summary.get("bytes", 0) <= 0:
        raise ArwError("ARW_UPSTREAM_TIMEOUT", "REA 证据产物为空（禁止 Stub 成功）")

    meta = out_dir / "summary.json"
    meta.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    summary["sha256"] = _sha256(meta)
    summary["path"] = str(out_dir)
    return summary

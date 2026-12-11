# -*- coding: utf-8 -*-
"""
R5 功能 CT 生成与一致性闸（零幻觉 · 全访问注释）。

作用：机械写出 capability.ct.json；schema+G_* 校验；写回 integrity。
业务关联：架构落地-优化步骤-真逆向R5功能CT执行.md · capability.ct.ANNOTATION.md。
上游：reverse_jobs.run_r5_code_and_live_verify / write_mvc。
下游：R5/代码包/capability.ct.json · register.json.ct 指针。
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CT_SCHEMA_VERSION = "1.2.0"
CT_SCHEMA_ID = "arw.capability.ct.v1"
CT_FILENAME = "capability.ct.json"

# section_index 强制覆盖键（G_DOC）
_DOC_SECTION_KEYS = {
    "doc",
    "ownership",
    "feature_points",
    "apis",
    "field_dictionary",
    "invoke_contract",
    "exports_for_ai",
    "dataflow",
    "chains",
    "integrity",
}

# 允许不被 feature 引用的 api（init/sql）
_API_REF_OPTIONAL = {"api.local_db_schema"}


def _agents_root() -> Path:
    """功能：定位 agents-to-system-design 根（含 03-机读契约）。"""
    # .../07-工程实现/后端-api/app/features/projects/capability_ct.py
    return Path(__file__).resolve().parents[5]


def ct_schema_path() -> Path:
    """功能：CT JSON Schema 绝对路径。"""
    return _agents_root() / "03-机读契约" / "capability.ct.schema.json"


def load_ct_schema() -> dict[str, Any]:
    """功能：加载 CT schema；缺失则抛 FileNotFoundError。"""
    path = ct_schema_path()
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("ct_schema_not_object")
    return raw


def canonical_json(obj: Any) -> str:
    """功能：规范化 JSON 字符串（排序键、无空白差）。"""
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def content_hash_for_ct(ct: dict[str, Any]) -> str:
    """
    功能：对 CT 做 sha256（排除 integrity；provenance.content_hash 置零后再算）。
    业务含义：防手改漂移；G_HASH 对账。
    """
    body = {k: v for k, v in ct.items() if k != "integrity"}
    prov = dict(body.get("provenance") or {})
    prov["content_hash"] = "sha256:" + ("0" * 64)
    body["provenance"] = prov
    digest = hashlib.sha256(canonical_json(body).encode("utf-8")).hexdigest()
    return f"sha256:{digest}"


def _tool_name(capability_id: str) -> str:
    """功能：capability_id → 工具名（字母数字下划线）。"""
    raw = re.sub(r"[^a-zA-Z0-9_]+", "_", capability_id.strip().lower()).strip("_")
    return (raw or "arw_capability")[:64]


def _lookup_inputs_schema() -> dict[str, Any]:
    """功能：主功能点入参 schema（投影真源）。"""
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "form_id": {
                "type": "string",
                "description": "可选覆盖 FormId；默认用包内配置",
            },
            "limit": {
                "type": "integer",
                "minimum": 1,
                "default": 50,
                "description": "最大返回行数",
            },
        },
        "required": [],
    }


def _lookup_outputs_schema(field_keys: list[str]) -> dict[str, Any]:
    """功能：主功能点出参 schema。"""
    row_props = {k: {"type": "string"} for k in field_keys}
    return {
        "type": "object",
        "required": ["ok", "mode", "capability_id", "form_id", "field_keys", "rows"],
        "properties": {
            "ok": {"type": "boolean"},
            "mode": {"type": "string"},
            "capability_id": {"type": "string"},
            "form_id": {"type": "string"},
            "field_keys": {"type": "array", "items": {"type": "string"}},
            "rows": {
                "type": "array",
                "items": {"type": "object", "properties": row_props},
            },
            "eq_meta": {"type": "object"},
            "error": {"type": "string"},
        },
    }


def build_capability_ct(
    *,
    capability_id: str,
    form_id: str,
    field_keys: list[str],
    gold_rows: list[dict[str, str]],
    ownership: dict[str, Any],
    business_verb: str,
    eq_paths: list[str],
    banned_hints: list[str] | None = None,
) -> dict[str, Any]:
    """
    功能：仅从证据参数机械组装 CT Fact + Projection + Hint 骨架。
    上游：run_r5；下游：validate_capability_ct / 落盘。
    """
    keys = list(field_keys)
    rows = list(gold_rows or [])
    example_row = dict(rows[0]) if rows else {k: "" for k in keys}
    tool = _tool_name(capability_id)
    title = str(ownership.get("function_name") or form_id or "能力") + "只读回查"
    summary = f"按 FormId={form_id} 只读查询并返回结构化行（FieldKeys={','.join(keys) or '未决议'}）。"
    description = (
        f"本能力对「{ownership.get('project_name')}/{ownership.get('module_name')}/"
        f"{ownership.get('function_name')}」做只读查询。包入口 index.run；"
        f"默认 local_db；可 http_session 调真源。禁止写操作、禁止猜字段。"
    )
    inputs = _lookup_inputs_schema()
    outputs = _lookup_outputs_schema(keys)
    now = datetime.now(timezone.utc).isoformat()

    field_dictionary: list[dict[str, Any]] = []
    for k in keys:
        field_dictionary.append(
            {
                "key": k,
                "label": k,
                "type": "string",
                "required": True,
                "source": "gold",
                "used_by": ["fp.lookup", "api.eq_http_session", "cap_biz_row"],
                "example": example_row.get(k, ""),
                "nullable": False,
                "business_meaning": f"源系统字段 {k} 的业务投影值，与黄金列对齐。",
            }
        )
    for env_key, meaning in (
        ("form_id", "源系统表单 FormId，标识本能力查询对象。"),
        ("limit", "查询返回行数上限，运行时入参，默认五十。"),
        ("capability_id", "本能力稳定路由标识，贯穿注册与审计。"),
        ("ARW_EQ_MODE", "适配器模式选择：local_db 或 http_session 等。"),
        ("ARW_EQ_BASE_URL", "真源站点根地址；仅环境变量，不入库。"),
        ("ARW_EQ_COOKIE", "会话 Cookie 环境变量名对应值；禁止提交明文。"),
    ):
        field_dictionary.append(
            {
                "key": env_key,
                "label": env_key,
                "type": "string",
                "required": env_key in {"form_id", "capability_id"},
                "source": "runtime" if not env_key.startswith("ARW_") else "reserved",
                "used_by": ["fp.lookup", "runtime"],
                "example": form_id if env_key == "form_id" else "",
                "nullable": True,
                "business_meaning": meaning,
            }
        )

    do_not = list(banned_hints or [])
    if not do_not:
        do_not = ["用户意图为写操作或审批", "FieldKeys 未决议", "查询目标 FormId 与本能力不一致"]

    neg = list(do_not)
    feature_points = [
        {
            "feature_id": "fp.init",
            "name": "一键初始化",
            "description": "创建本地 sqlite 并写入元数据与黄金业务种子，供 local_db 独立演示。",
            "entry": {
                "kind": "cli",
                "target": "scripts/init_all.py",
                "cwd_hint": "R5/代码包",
            },
            "api_refs": ["api.local_db_schema"],
            "inputs": {"type": "object", "additionalProperties": False, "properties": {}},
            "outputs": {
                "type": "object",
                "properties": {"exit_code": {"type": "integer"}, "db_path": {"type": "string"}},
            },
            "side_effects": "write_local_db",
            "examples": [{}],
        },
        {
            "feature_id": "fp.lookup",
            "name": title,
            "description": description,
            "entry": {
                "kind": "python_callable",
                "target": "index.py",
                "callable": "run",
                "cwd_hint": "R5/代码包",
            },
            "api_refs": [
                "api.package_run",
                "api.eq_local_db",
                "api.eq_http_session",
                "api.eq_fixture",
            ],
            "inputs": inputs,
            "outputs": outputs,
            "side_effects": "read_external",
            "examples": [{"input": {"limit": 20}, "output_row_example": example_row}],
        },
        {
            "feature_id": "fp.self_check",
            "name": "包内自检",
            "description": "在 local_db 模式下验证出数与 field_keys 合同，确保功能包可独立验收。",
            "entry": {
                "kind": "cli",
                "target": "scripts/self_check.py",
                "cwd_hint": "R5/代码包",
            },
            "api_refs": ["api.package_run", "api.eq_local_db"],
            "inputs": {"type": "object", "additionalProperties": False, "properties": {}},
            "outputs": {
                "type": "object",
                "properties": {
                    "ok": {"type": "boolean"},
                    "row_count": {"type": "integer"},
                    "mode": {"type": "string"},
                },
            },
            "side_effects": "none",
            "examples": [],
        },
    ]

    apis = [
        {
            "api_id": "api.package_run",
            "name": "包主入口 run",
            "protocol": "python",
            "direction": "inbound_package",
            "operation": {
                "method_or_callable": "run",
                "path_or_module": "index.py",
                "operation_id": "package_run",
            },
            "input_schema": inputs,
            "output_schema": outputs,
            "errors": [{"code": "eq_failed", "when": "下游适配器失败", "http_status": None}],
            "auth": {
                "required": False,
                "scheme": "none",
                "env_vars": [],
                "secret_policy": "no_plaintext_in_repo",
            },
            "notes": "AI 与脚本调测的首选稳定入口，转调 controller。",
        },
        {
            "api_id": "api.eq_local_db",
            "name": "local_db 业务行读取",
            "protocol": "local_db",
            "direction": "local",
            "operation": {
                "method_or_callable": "execute_bill_query",
                "path_or_module": "db/业务/execute_bill_query.py",
                "operation_id": "eq_local_db",
            },
            "input_schema": {
                "type": "object",
                "required": ["form_id", "field_keys"],
                "properties": {
                    "form_id": {"type": "string"},
                    "field_keys": {"type": "array", "items": {"type": "string"}},
                    "limit": {"type": "integer"},
                },
            },
            "output_schema": {"type": "object", "properties": {"ok": {"type": "boolean"}, "rows": {"type": "array"}}},
            "errors": [
                {
                    "code": "local_db_empty_or_uninitialized",
                    "when": "未 init 或无种子",
                    "http_status": None,
                }
            ],
            "auth": {
                "required": False,
                "scheme": "none",
                "env_vars": ["ARW_EQ_MODE"],
                "secret_policy": "n/a",
            },
            "notes": "独立可跑硬门禁端口，读取 cap_biz_row 黄金种子。",
        },
        {
            "api_id": "api.eq_http_session",
            "name": "ExecuteBillQuery HTTP 会话",
            "protocol": "http",
            "direction": "outbound_source",
            "operation": {
                "method_or_callable": "POST",
                "path_or_module": (eq_paths[0] if eq_paths else ""),
                "operation_id": "ExecuteBillQuery",
            },
            "input_schema": {
                "type": "object",
                "properties": {
                    "data": {
                        "type": "object",
                        "properties": {
                            "FormId": {"type": "string"},
                            "FieldKeys": {"type": "string"},
                            "Limit": {"type": "integer"},
                        },
                        "required": ["FormId", "FieldKeys"],
                    }
                },
            },
            "output_schema": {"type": "array", "items": {"type": "array"}},
            "errors": [
                {
                    "code": "http_session_base_url_missing",
                    "when": "缺 ARW_EQ_BASE_URL",
                    "http_status": None,
                },
                {
                    "code": "http_session_credentials_missing",
                    "when": "缺 ARW_EQ_COOKIE",
                    "http_status": None,
                },
            ],
            "auth": {
                "required": True,
                "scheme": "cookie",
                "env_vars": ["ARW_EQ_BASE_URL", "ARW_EQ_COOKIE", "ARW_EQ_MODE"],
                "secret_policy": "env_only_never_commit",
            },
            "notes": "真源只读查询；缺凭证必须失败，禁止假绿。",
        },
        {
            "api_id": "api.eq_fixture",
            "name": "fixture / cdp_bridge 注入",
            "protocol": "python",
            "direction": "inbound_package",
            "operation": {
                "method_or_callable": "execute_bill_query",
                "path_or_module": "db/业务/execute_bill_query.py",
                "operation_id": "eq_fixture",
            },
            "input_schema": {
                "type": "object",
                "description": "经 ARW_EQ_FIXTURE_JSON 注入",
            },
            "output_schema": {"type": "object", "properties": {"ok": {"type": "boolean"}, "rows": {"type": "array"}}},
            "errors": [{"code": "eq_fixture_missing", "when": "未注入 JSON", "http_status": None}],
            "auth": {
                "required": False,
                "scheme": "none",
                "env_vars": ["ARW_EQ_MODE", "ARW_EQ_FIXTURE_JSON"],
                "secret_policy": "n/a",
            },
            "notes": "单测与平台 CDP 核验注入通道，非业务默认端口。",
        },
        {
            "api_id": "api.local_db_schema",
            "name": "叶包 SQLite 六表",
            "protocol": "sql",
            "direction": "local",
            "operation": {
                "method_or_callable": "executescript",
                "path_or_module": "sql/001_schema.sql",
                "operation_id": "init_schema",
            },
            "input_schema": {"type": "object", "additionalProperties": False},
            "output_schema": {"type": "object"},
            "errors": [],
            "auth": {
                "required": False,
                "scheme": "none",
                "env_vars": [],
                "secret_policy": "n/a",
            },
            "notes": "一键创表脚本，含 meta/字段/业务行/审计表结构。",
        },
    ]

    ct: dict[str, Any] = {
        "schema": CT_SCHEMA_ID,
        "schema_version": CT_SCHEMA_VERSION,
        "capability_id": capability_id,
        "title": title,
        "summary": summary,
        "description": description,
        "ownership": {
            "project_name": str(ownership.get("project_name") or ""),
            "module_name": str(ownership.get("module_name") or ""),
            "function_name": str(ownership.get("function_name") or ""),
            "system_label": str(ownership.get("system_label") or ownership.get("project_name") or ""),
            "path": str(ownership.get("path") or ""),
            "project_id": str(ownership.get("project_id") or ""),
            "node_id": str(ownership.get("node_id") or ""),
        },
        "taxonomy": {
            "domain": str(ownership.get("domain") or "oa"),
            "system_layer": str(ownership.get("system_layer") or "erp"),
            "business_verb": business_verb or "lookup",
            "tags": ["readonly", form_id, "ExecuteBillQuery"],
        },
        "status": "draft",
        "fidelity": "F1",
        "risk_class": "R0_read",
        "what_it_can_do": [
            "按决议 FieldKeys 返回结构化行",
            "一键 init 后 local_db 独立演示",
            "配置会话后 http_session 只读真源",
        ],
        "what_it_cannot_do": [
            "不能写改源系统单据",
            "不能在缺凭证时假装已连真源",
            "不能替代 R6 平台 Agent 挂载",
        ],
        "do_not_use_when": do_not,
        "composition": {
            "composable_with": [],
            "requires_upstream": [],
            "conflicts_with": [],
            "suggested_chains": [],
        },
        "feature_points": feature_points,
        "apis": apis,
        "field_dictionary": field_dictionary,
        "errors": [
            {
                "code": "local_db_empty_or_uninitialized",
                "when": "未执行 init_all 或种子为空",
                "recovery": "python scripts/init_all.py",
            },
            {
                "code": "http_session_credentials_missing",
                "when": "http_session 缺 Cookie",
                "recovery": "设置 ARW_EQ_COOKIE 或改用 local_db",
            },
            {
                "code": "eq_fixture_missing",
                "when": "fixture 模式未注入",
                "recovery": "注入 ARW_EQ_FIXTURE_JSON 或改 mode",
            },
            {
                "code": "field_keys_unresolved",
                "when": "无法决议 FieldKeys",
                "recovery": "补 R2/黄金 fieldKeys 后重跑 R5",
            },
        ],
        "runtime": {
            "language": "python",
            "package_root": "R5/代码包",
            "init": "scripts/init_all.py",
            "modes": ["local_db", "http_session", "fixture", "cdp_bridge"],
            "data_store": "data/capability.sqlite",
            "requirements": "requirements.txt",
        },
        "invoke_contract": {
            "primary_entry": {"python": "index.py", "callable": "run"},
            "mcp_projection": {
                "name": tool,
                "title": title,
                "description": description,
                "inputSchema": inputs,
                "outputSchema": outputs,
            },
            "openai_projection": {
                "type": "function",
                "function": {
                    "name": tool,
                    "description": description,
                    "parameters": inputs,
                    "strict": True,
                },
            },
            "anthropic_projection": {
                "name": tool,
                "description": description,
                "input_schema": inputs,
                "strict": True,
                "input_examples": [{"limit": 20}],
            },
        },
        "evidence_refs": ["../R1/", "../R3/", "../R4/", "./register.json"],
        "exports_for_ai": {
            "layer": "hint",
            "routing_hints": [
                str(ownership.get("function_name") or ""),
                form_id,
                business_verb or "lookup",
            ],
            "slot_filling_order": ["limit"],
            "negative_examples": neg,
        },
        "source_system": {
            "vendor": str(ownership.get("system_label") or ownership.get("project_name") or ""),
            "form_id": form_id,
            "primary_endpoint_kind": "ExecuteBillQuery",
            "endpoint_paths": list(eq_paths),
        },
        "provenance": {
            "generator": "arw.r5.capability_ct.v1",
            "generated_from": [
                "../R1/",
                "../R3/",
                "../R4/capability.draft.json",
                "./register.json",
                "./db/部署/runtime_config.py",
            ],
            "content_hash": "sha256:" + ("0" * 64),
            "inputs_digest": f"{form_id}:{','.join(keys)}:gold{len(rows)}",
        },
        "dataflow": [],
        "chains": [],
        "doc": {
            "schema_ref": CT_SCHEMA_ID,
            "schema_version": CT_SCHEMA_VERSION,
            "how_to_read": (
                "先读 ownership 与 summary，再读 feature_points 与 invoke_contract；"
                "exports_for_ai 仅 Hint；integrity.ok 为假则禁止注册。"
            ),
            "layer_legend": {
                "fact": "证据/代码机填；AI 调用必信",
                "projection": "由 Fact 派生的 MCP/OpenAI/Anthropic 工具合同",
                "hint": "路由暗示；不得改 inputSchema",
                "integrity": "闸门结果；ok!=true 拒注册",
            },
            "section_index": [
                {"key": "doc", "title": "阅读地图", "layer": "fact"},
                {"key": "ownership", "title": "归属", "layer": "fact"},
                {"key": "taxonomy", "title": "分类", "layer": "fact"},
                {"key": "what_it_can_do", "title": "能做什么", "layer": "fact"},
                {"key": "feature_points", "title": "功能点与入口", "layer": "fact"},
                {"key": "apis", "title": "API 入出参", "layer": "fact"},
                {"key": "field_dictionary", "title": "字段字典", "layer": "fact"},
                {"key": "invoke_contract", "title": "AI 调用投影", "layer": "projection"},
                {"key": "exports_for_ai", "title": "路由暗示", "layer": "hint"},
                {"key": "dataflow", "title": "数据流", "layer": "fact"},
                {"key": "chains", "title": "结构化链路", "layer": "fact"},
                {"key": "provenance", "title": "溯源", "layer": "fact"},
                {"key": "integrity", "title": "过闸证明", "layer": "integrity"},
            ],
        },
        "integrity": {"ok": False, "checks": [], "checked_at": now},
        "generated_at": now,
        "generator": "arw.r5.capability_ct.v1",
    }
    ct["provenance"]["content_hash"] = content_hash_for_ct(ct)
    return ct


def validate_capability_ct(
    code_dir: Path,
    ct: dict[str, Any],
    *,
    field_keys: list[str],
) -> dict[str, Any]:
    """
    功能：执行 L0/L1/G_DOC 全量检查，返回 integrity 对象。
    上游：write/run_r5；下游：是否允许 package_ready。
    """
    checks: list[dict[str, Any]] = []
    now = datetime.now(timezone.utc).isoformat()

    def add(cid: str, ok: bool, detail: str = "") -> None:
        checks.append({"id": cid, "ok": ok, "detail": detail})

    # G_SCHEMA
    try:
        from jsonschema import Draft202012Validator

        schema = load_ct_schema()
        Draft202012Validator.check_schema(schema)
        # validate without requiring integrity.ok true — use copy with temp integrity
        probe = json.loads(json.dumps(ct))
        errs = list(Draft202012Validator(schema).iter_errors(probe))
        if errs:
            add("G_SCHEMA", False, errs[0].message[:200])
        else:
            add("G_SCHEMA", True, CT_SCHEMA_VERSION)
    except Exception as exc:  # noqa: BLE001
        add("G_SCHEMA", False, f"ct_schema_invalid:{exc}")

    # G_TREE
    missing_targets: list[str] = []
    for fp in ct.get("feature_points") or []:
        if not isinstance(fp, dict):
            continue
        entry = fp.get("entry") if isinstance(fp.get("entry"), dict) else {}
        target = str(entry.get("target") or "").strip()
        if not target:
            missing_targets.append(str(fp.get("feature_id")))
            continue
        if not (code_dir / target).exists():
            missing_targets.append(target)
    add(
        "G_TREE",
        not missing_targets,
        "ok" if not missing_targets else "ct_entry_missing:" + ",".join(missing_targets[:6]),
    )

    # G_FIELDS
    dict_keys = {
        str(f.get("key"))
        for f in (ct.get("field_dictionary") or [])
        if isinstance(f, dict) and f.get("key")
    }
    uncovered = [k for k in field_keys if k not in dict_keys]
    add(
        "G_FIELDS",
        not uncovered,
        "ok" if not uncovered else "ct_field_uncovered:" + ",".join(uncovered),
    )

    # G_API_REF
    apis = [a for a in (ct.get("apis") or []) if isinstance(a, dict)]
    api_ids = {str(a.get("api_id")) for a in apis if a.get("api_id")}
    bad_refs: list[str] = []
    referenced: set[str] = set()
    for fp in ct.get("feature_points") or []:
        if not isinstance(fp, dict):
            continue
        for ref in fp.get("api_refs") or []:
            r = str(ref)
            referenced.add(r)
            if r not in api_ids:
                bad_refs.append(r)
    orphans = [aid for aid in api_ids if aid not in referenced and aid not in _API_REF_OPTIONAL]
    # local_db_schema is referenced by fp.init — should be fine
    ok_api = not bad_refs and not orphans
    add(
        "G_API_REF",
        ok_api,
        "ok" if ok_api else f"ct_api_orphan:{','.join((bad_refs + orphans)[:8])}",
    )

    # G_PROJ_NAME
    inv = ct.get("invoke_contract") if isinstance(ct.get("invoke_contract"), dict) else {}
    mcp = inv.get("mcp_projection") if isinstance(inv.get("mcp_projection"), dict) else {}
    oai = inv.get("openai_projection") if isinstance(inv.get("openai_projection"), dict) else {}
    ant = inv.get("anthropic_projection") if isinstance(inv.get("anthropic_projection"), dict) else {}
    oai_fn = oai.get("function") if isinstance(oai.get("function"), dict) else {}
    names = [str(mcp.get("name") or ""), str(oai_fn.get("name") or ""), str(ant.get("name") or "")]
    add(
        "G_PROJ_NAME",
        bool(names[0]) and names[0] == names[1] == names[2],
        names[0] or "ct_projection_name_mismatch",
    )

    # G_PROJ_INPUT
    main_fp = None
    for fp in ct.get("feature_points") or []:
        if isinstance(fp, dict) and fp.get("feature_id") == "fp.lookup":
            main_fp = fp
            break
    main_in = main_fp.get("inputs") if isinstance(main_fp, dict) else None
    mcp_in = mcp.get("inputSchema")
    oai_in = oai_fn.get("parameters")
    ant_in = ant.get("input_schema")
    try:
        same = (
            canonical_json(main_in) == canonical_json(mcp_in) == canonical_json(oai_in) == canonical_json(ant_in)
        )
    except (TypeError, ValueError):
        same = False
    add("G_PROJ_INPUT", bool(same), "ok" if same else "ct_projection_drift")

    # G_EXAMPLES — 示例行键 ⊆ dictionary
    bad_ex = False
    for fp in ct.get("feature_points") or []:
        if not isinstance(fp, dict):
            continue
        for ex in fp.get("examples") or []:
            if not isinstance(ex, dict):
                continue
            row = ex.get("output_row_example")
            if isinstance(row, dict):
                for rk in row:
                    if str(rk) not in dict_keys and field_keys:
                        # allow only declared field keys from gold
                        if str(rk) not in field_keys:
                            bad_ex = True
    add("G_EXAMPLES", not bad_ex, "ok" if not bad_ex else "ct_example_ungrounded")

    # G_REGISTER
    reg_path = code_dir / "register.json"
    ct_path = code_dir / CT_FILENAME
    reg_ok = False
    detail = "ct_register_pointer"
    if reg_path.is_file() and ct_path.is_file():
        try:
            reg = json.loads(reg_path.read_text(encoding="utf-8"))
            reg_ok = isinstance(reg, dict) and reg.get("ct") == CT_FILENAME
            detail = "ok" if reg_ok else "ct_register_pointer"
        except (OSError, json.JSONDecodeError):
            reg_ok = False
    add("G_REGISTER", reg_ok, detail)

    # G_HASH
    expect = content_hash_for_ct(ct)
    got = str((ct.get("provenance") or {}).get("content_hash") or "")
    add("G_HASH", got == expect, "ok" if got == expect else "ct_hash_mismatch")

    # G_DOC
    doc = ct.get("doc") if isinstance(ct.get("doc"), dict) else {}
    doc_ok = True
    doc_detail = "ok"
    if not doc.get("how_to_read") or not isinstance(doc.get("layer_legend"), dict):
        doc_ok = False
        doc_detail = "ct_doc_missing"
    idx = doc.get("section_index") if isinstance(doc.get("section_index"), list) else []
    idx_keys = {str(i.get("key")) for i in idx if isinstance(i, dict)}
    if not _DOC_SECTION_KEYS.issubset(idx_keys):
        doc_ok = False
        doc_detail = "ct_doc_index_incomplete"
    for f in ct.get("field_dictionary") or []:
        if not isinstance(f, dict):
            continue
        bm = str(f.get("business_meaning") or "")
        if len(bm) < 8:
            doc_ok = False
            doc_detail = "ct_doc_field_undocumented"
            break
    for fp in ct.get("feature_points") or []:
        if isinstance(fp, dict) and len(str(fp.get("description") or "")) < 20:
            doc_ok = False
            doc_detail = "ct_doc_feature_undocumented"
            break
    for a in apis:
        if len(str(a.get("notes") or "")) < 8:
            doc_ok = False
            doc_detail = "ct_doc_api_undocumented"
            break
    add("G_DOC", doc_ok, doc_detail)

    ok = all(bool(c.get("ok")) for c in checks)
    return {"ok": ok, "checks": checks, "checked_at": now}


def write_capability_ct(
    code_dir: Path,
    *,
    capability_id: str,
    form_id: str,
    field_keys: list[str],
    gold_rows: list[dict[str, str]],
    ownership: dict[str, Any],
    business_verb: str,
    eq_paths: list[str] | None = None,
    banned_hints: list[str] | None = None,
) -> dict[str, Any]:
    """
    功能：写 CT + 更新 register.ct 指针 + 跑闸写回 integrity/status。
    返回：{ct, integrity, path}。
    """
    code_dir.mkdir(parents=True, exist_ok=True)
    paths = eq_paths or [
        "/k3cloud/Kingdee.BOS.WebApi.ServicesStub.DynamicFormService.ExecuteBillQuery.common.kdsvc",
        "/k3cloud/Kingdee.BOS.ServiceFacade.ServicesStub.DynamicForm.DynamicFormService.ExecuteBillQuery.common.kdsvc",
    ]
    ct = build_capability_ct(
        capability_id=capability_id,
        form_id=form_id,
        field_keys=field_keys,
        gold_rows=gold_rows,
        ownership=ownership,
        business_verb=business_verb,
        eq_paths=paths,
        banned_hints=banned_hints,
    )

    # register pointer before G_REGISTER
    reg_path = code_dir / "register.json"
    reg: dict[str, Any]
    if reg_path.is_file():
        try:
            raw = json.loads(reg_path.read_text(encoding="utf-8"))
            reg = raw if isinstance(raw, dict) else {}
        except (OSError, json.JSONDecodeError):
            reg = {}
    else:
        reg = {
            "capability_id": capability_id,
            "form_id": form_id,
            "field_keys": field_keys,
            "entry": "index:run",
            "invoke": {"python": "index.py", "callable": "run"},
        }
    reg["ct"] = CT_FILENAME
    reg["capability_id"] = capability_id
    reg_path.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # write CT draft then validate (file must exist for G_REGISTER)
    ct_path = code_dir / CT_FILENAME
    ct_path.write_text(json.dumps(ct, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    integrity = validate_capability_ct(code_dir, ct, field_keys=field_keys)
    ct["integrity"] = integrity
    if integrity.get("ok"):
        ct["status"] = "package_ready"
        reg["status"] = "package_ready"
    else:
        ct["status"] = "draft"
        reg["status"] = "draft_skeleton"
    # hash 不含 integrity，保持原 hash
    ct_path.write_text(json.dumps(ct, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    reg_path.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"ct": ct, "integrity": integrity, "path": str(ct_path)}

"""
功能预核档案卡抽取（确定性 · 抗幻觉）。

作用：从金蝶 ObjectType + FKERNELXML 抽出本功能事实，并生成可追溯 blurb + 业务流草稿。
业务关联：详情确认必须贴合本功能，禁止万能模版空确认。
上游：catalog_jobs 结构预核。下游：structure_json.profile → 前端档案卡。
关联：架构落地-优化步骤-功能预核档案卡.md · 预核业务流呈现与核查.md。
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from adapters.function_profile.business_flow import build_business_flow

_TABLE_NAME_RE = re.compile(
    r"<(?:[\w]+:)?TableName[^>]*>([^<]+)</(?:[\w]+:)?TableName>",
    re.IGNORECASE,
)
# 常见属性写法：Key="FNumber" Name="编码" 或子元素
_FIELD_ATTR_RE = re.compile(
    r'<(?:[\w]+:)?Field\b[^>]*?\bKey="([^"]+)"[^>]*?\b(?:Name|Caption)="([^"]+)"',
    re.IGNORECASE,
)
_FIELD_ATTR_RE2 = re.compile(
    r'<(?:[\w]+:)?Field\b[^>]*?\b(?:Name|Caption)="([^"]+)"[^>]*?\bKey="([^"]+)"',
    re.IGNORECASE,
)
_OP_ATTR_RE = re.compile(
    r'<(?:[\w]+:)?FormOperation\b[^>]*?\bId="([^"]+)"[^>]*?\bName="([^"]+)"',
    re.IGNORECASE,
)
_OP_ATTR_RE2 = re.compile(
    r'<(?:[\w]+:)?FormOperation\b[^>]*?\bName="([^"]+)"[^>]*?\bId="([^"]+)"',
    re.IGNORECASE,
)
# 金蝶云星空 FKERNELXML 实测常见：<FormOperation action="edit" oid="uuid">（非 Id/Name）
# 单据 Save/Submit/Audit 常包在 FormOperation 体内 ClassName 后缀，外层仍写 action="edit"
_OP_TAG_RE = re.compile(r"<(?:[\w]+:)?FormOperation\b([^>]*)/?>", re.IGNORECASE)
_FO_BLOCK_RE = re.compile(
    r"<(?:[\w]+:)?FormOperation\b([^>]*)(?:/>|>(.*?)</(?:[\w]+:)?FormOperation>)",
    re.IGNORECASE | re.DOTALL,
)
_CLASSNAME_RE = re.compile(r"<ClassName>([^<]+)</ClassName>", re.IGNORECASE)
_OP_NAME_RE = re.compile(r"<OperationName>([^<]*)</OperationName>", re.IGNORECASE)
_INNER_ID_RE = re.compile(r"<Id>([^<]+)</Id>", re.IGNORECASE)
# 属性上的动作才进惯序；edit/remove 空壳不单列
_ACTION_LIFECYCLE = {
    "draft": "Draft",
    "save": "Save",
    "submit": "Submit",
    "audit": "Audit",
    "unaudit": "UnAudit",
    "delete": "Delete",
}
_LIFECYCLE_ZH = {
    "Draft": "暂存",
    "Save": "保存",
    "Submit": "提交",
    "Audit": "审核",
    "UnAudit": "反审核",
    "Delete": "删除",
}
_ATTR_RE = re.compile(r'([A-Za-z_]+)="([^"]*)"')
# 惯序规则用的规范 Id（小写 action → 规范码）
_ACTION_CANON = {
    "draft": "Draft",
    "save": "Save",
    "submit": "Submit",
    "audit": "Audit",
    "unaudit": "UnAudit",
    "delete": "Delete",
    "remove": "Delete",  # 星空常见 action=remove
    "edit": "Edit",
    "view": "View",
    "new": "New",
    "copy": "Copy",
    "close": "Close",
    "enable": "Enable",
    "disable": "Disable",
}
# 仅认生命周期/单据动作后缀；QuotationEdit 等编辑插件不映射为独立步骤
_PLUGIN_OP_SUFFIX = {
    "draft": "Draft",
    "save": "Save",
    "submit": "Submit",
    "audit": "Audit",
    "unaudit": "UnAudit",
    "delete": "Delete",
    "remove": "Delete",
}
_HEAD_ENTITY_RE = re.compile(r"<(?:[\w]+:)?HeadEntity\b", re.IGNORECASE)

_SETTING_HINTS = ("设置", "权限", "参数", "导入", "导出", "打印模板", "分配", "初始化")
_REPORT_HINTS = ("报表", "分析表", "看板", "仪表盘")
_BILL_HINTS = ("订单", "单据", "申请", "入库", "出库", "发票", "凭证", "通知单")


def _dedupe_tables(names: list[str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for n in names:
        t = (n or "").strip()
        if not t or t in seen:
            continue
        seen.add(t)
        out.append(t)
    return out


def extract_tables(xml: str) -> list[str]:
    if not xml:
        return []
    return _dedupe_tables([m.group(1) for m in _TABLE_NAME_RE.finditer(xml[:800_000])])


def extract_fields(xml: str, *, limit: int = 12) -> list[dict[str, str]]:
    if not xml:
        return []
    chunk = xml[:800_000]
    found: list[dict[str, str]] = []
    seen: set[str] = set()
    for m in _FIELD_ATTR_RE.finditer(chunk):
        key, name = m.group(1).strip(), m.group(2).strip()
        if key in seen:
            continue
        seen.add(key)
        found.append({"key": key, "name": name})
        if len(found) >= limit:
            return found
    for m in _FIELD_ATTR_RE2.finditer(chunk):
        name, key = m.group(1).strip(), m.group(2).strip()
        if key in seen:
            continue
        seen.add(key)
        found.append({"key": key, "name": name})
        if len(found) >= limit:
            break
    return found


def _op_attrs(attr_blob: str) -> dict[str, str]:
    return {k: v for k, v in _ATTR_RE.findall(attr_blob or "")}


def _canon_op_id(attrs: dict[str, str]) -> tuple[str, str]:
    """
    从 FormOperation 属性得到 (id, name)。

    优先平台 Id/Name；否则用 action（规范大小写）+ oid 作证据辅键。
    """
    classic_id = (attrs.get("Id") or attrs.get("id") or "").strip()
    classic_name = (attrs.get("Name") or attrs.get("name") or "").strip()
    action = (attrs.get("action") or attrs.get("Action") or "").strip()
    oid = (attrs.get("oid") or attrs.get("Oid") or "").strip()
    if classic_id:
        return classic_id, classic_name or classic_id
    if action:
        canon = _ACTION_CANON.get(action.lower(), action[0].upper() + action[1:] if action else action)
        title = classic_name or action
        # id 用规范码便于惯序边；uuid 进 name 后缀避免完全丢失
        return canon, title if not oid else f"{title}"
    if oid:
        return oid, classic_name or oid[:8]
    return "", ""


def _plugin_ops_from_body(body: str) -> list[tuple[str, str]]:
    """
    从 FormOperation 体内 ServicePlugin ClassName 取单据动作。

    星空单据常见：外层 action="edit"，真实 Save/Submit/Audit 在
    ClassName 末段（如 Kingdee...SalQuation.Save, ...）。
    仅映射生命周期后缀，避免把 *Edit 插件当成步骤。
    """
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    for m in _CLASSNAME_RE.finditer(body or ""):
        raw = (m.group(1) or "").split(",")[0].strip()
        short = raw.rsplit(".", 1)[-1].strip()
        if not short:
            continue
        canon = _PLUGIN_OP_SUFFIX.get(short.lower())
        if not canon or canon in seen:
            continue
        seen.add(canon)
        out.append((canon, short))
    return out


def _operation_name(body: str) -> str:
    """FormOperation 体内的中文操作名。没有则空。"""
    m = _OP_NAME_RE.search(body or "")
    return (m.group(1) or "").strip() if m else ""


def _leaf_id(body: str, attrs: dict[str, str], op_name: str) -> str:
    """
    非惯序叶子的稳定 Id。

    优先体内 Id，其次可读 oid（引出的 ExportData），最后用中文名。
    纯 uuid 不当成用户能读的编号。
    """
    m = _INNER_ID_RE.search(body or "")
    if m and (m.group(1) or "").strip():
        return m.group(1).strip()
    oid = (attrs.get("oid") or attrs.get("Oid") or "").strip()
    if oid and not re.fullmatch(r"[0-9a-fA-F-]{32,36}", oid):
        return oid
    return op_name


def extract_ops(xml: str, *, limit: int | None = None) -> list[dict[str, str]]:
    """
    抽取 FormOperation。每个操作至多一条。

    兼容：
    - 经典 Id/Name 属性
    - 星空常见 action + oid（2026-10-22 对 BD_OPERATOR FKERNELXML 核实）
    - 星空单据：FormOperation 体内 ClassName 后缀 Save/Submit/Audit
      （2026-10-22 对 SAL_QUOTATION 活库核实：外层 action=edit）

    标题：有 OperationName 用中文名；否则惯序后缀用保存/提交/审核。
    纯 action=edit / action=remove、又没有中文名和惯序插件的空壳不单列。
    惯序 Id 仍是 Save/Submit/Audit，边规则不改。

    limit=None：全量（硬顶 500）；正整数：上限截断。
    """
    if not xml:
        return []
    hard_cap = 500 if limit is None else max(1, int(limit))
    chunk = xml[:800_000]
    found: list[dict[str, str]] = []
    seen: set[str] = set()

    def _add(oid: str, name: str) -> bool:
        if not oid or oid in seen:
            return len(found) >= hard_cap
        seen.add(oid)
        found.append({"id": oid, "name": name or oid})
        return len(found) >= hard_cap

    for m in _OP_ATTR_RE.finditer(chunk):
        if _add(m.group(1).strip(), m.group(2).strip()):
            return found
    for m in _OP_ATTR_RE2.finditer(chunk):
        if _add(m.group(2).strip(), m.group(1).strip()):
            return found
    # 块扫描：惯序插件保持 Save/Submit/Audit；其余一操作一条中文名；空壳跳过
    for m in _FO_BLOCK_RE.finditer(chunk):
        attrs = _op_attrs(m.group(1))
        body = m.group(2) if m.lastindex and m.lastindex >= 2 and m.group(2) is not None else ""
        op_name = _operation_name(body)
        plugins = _plugin_ops_from_body(body)
        if plugins:
            for canon, short in plugins:
                if _add(canon, op_name or _LIFECYCLE_ZH.get(canon, short)):
                    return found
            continue
        action = (attrs.get("action") or attrs.get("Action") or "").strip().lower()
        canon = _ACTION_LIFECYCLE.get(action, "")
        if canon:
            if _add(canon, op_name or _LIFECYCLE_ZH.get(canon, canon)):
                return found
            continue
        if op_name:
            if _add(_leaf_id(body, attrs, op_name), op_name):
                return found
            continue
    # 兜底：仅开标签。空壳 edit/remove 仍然不单列。
    if not found:
        for m in _OP_TAG_RE.finditer(chunk):
            attrs = _op_attrs(m.group(1))
            action = (attrs.get("action") or attrs.get("Action") or "").strip().lower()
            canon = _ACTION_LIFECYCLE.get(action, "")
            if canon:
                if _add(canon, _LIFECYCLE_ZH.get(canon, canon)):
                    return found
                continue
            if (attrs.get("Id") or attrs.get("id") or "").strip():
                oid, name = _canon_op_id(attrs)
                if _add(oid, name):
                    return found
    return found


def classify_kind(
    *,
    menu_name: str,
    form_id: str,
    xml: str,
) -> dict[str, Any]:
    name = menu_name or ""
    evidence: list[str] = []
    if any(k in name for k in _SETTING_HINTS):
        evidence.append(f"name_hint:setting")
        return {"kind": "setting", "label_zh": "设置/参数类", "evidence": evidence}
    if any(k in name for k in _REPORT_HINTS):
        evidence.append("name_hint:report")
        return {"kind": "report", "label_zh": "报表/分析类", "evidence": evidence}
    has_head = bool(_HEAD_ENTITY_RE.search(xml or ""))
    if has_head:
        evidence.append("xml:HeadEntity")
    if any(k in name for k in _BILL_HINTS) or (has_head and "LIST" not in (form_id or "").upper()):
        if any(k in name for k in _BILL_HINTS) or (
            has_head and not name.endswith("列表") and "列表" not in name
        ):
            evidence.append("name_or_xml:bill")
            return {"kind": "bill", "label_zh": "业务单据类", "evidence": evidence}
    if "列表" in name or name.endswith("列表") or has_head:
        evidence.append("name_hint:list_or_head")
        return {"kind": "base_list", "label_zh": "基础资料/列表类", "evidence": evidence}
    return {
        "kind": "unknown",
        "label_zh": "类型待定（证据不足）",
        "evidence": evidence or ["insufficient_evidence"],
    }


def build_blurb(
    *,
    menu_name: str,
    object_name: str,
    form_id: str,
    label_zh: str,
    main_table: str,
    physical_ok: bool,
    fields: list[dict[str, str]],
) -> dict[str, Any]:
    title = (object_name or menu_name or form_id or "未命名功能").strip()
    refs = ["identity.object_name", "classify.label_zh"]
    parts = [f"「{title}」属于{label_zh}"]
    if form_id:
        parts.append(f"（业务对象 {form_id}）")
    if main_table:
        ok_zh = "，库中已有对应表" if physical_ok else "，库表未核验或不存在"
        parts.append(f"。主数据落在表 {main_table}{ok_zh}。")
        refs.append("structure.main_table")
    else:
        parts.append("。")
    if fields:
        sample = "、".join(f"{f.get('name') or f.get('key')}" for f in fields[:5])
        parts.append(f"界面常见字段如：{sample}。")
        refs.append("fields")
    return {
        "text": "".join(parts),
        "evidence_refs": refs,
        "mode": "deterministic_template",
    }


def human_gate_questions(kind: str, *, menu_name: str, object_name: str) -> list[str]:
    title = object_name or menu_name or "该功能"
    base = [
        f"【应答是】用户能否主要在「{title}」里办完一件完整事，而不必同时打开同模块其它菜单？",
        f"【应答是】你能否用一句话说清「{title}」：给什么 → 做什么 → 得到什么？",
    ]
    if kind == "setting":
        base.append("【应答否才勾】它是否主要是参数/权限配置？（是 → 不要勾独立能力）")
    elif kind == "report":
        base.append("【应答否才勾】它是否只读报表/看板？（是 → 不要勾独立能力）")
    elif kind == "bill":
        base.append(
            f"【应答是】「{title}」是否一张可独立保存/提交的业务单据，而不是别的单的附属页？"
        )
    else:
        base.append(
            "【应答否才勾】它是否设置/权限/导入导出/纯报表入口？（是 → 不要勾独立能力）"
        )
    return base


def build_profile(
    *,
    menu_name: str,
    path: str,
    form_id: str,
    object_name: str,
    xml: str,
    main_table: str,
    physical_table_ok: bool,
) -> dict[str, Any]:
    tables = extract_tables(xml)
    if main_table and main_table not in tables:
        tables = [main_table, *tables]
    entry_tables = [t for t in tables if t != main_table][:8]
    fields = extract_fields(xml)
    # 业务流用全量 ops；档案卡折叠区仍展示全量（诚实，非抽样冒充）
    ops = extract_ops(xml, limit=None)
    classify = classify_kind(menu_name=menu_name, form_id=form_id, xml=xml)
    blurb = build_blurb(
        menu_name=menu_name,
        object_name=object_name,
        form_id=form_id,
        label_zh=str(classify.get("label_zh") or ""),
        main_table=main_table,
        physical_ok=physical_table_ok,
        fields=fields,
    )
    # F4：本切片不探活转换/流程表 → 显式 absent，禁止编环
    business_flow = build_business_flow(
        ops,
        sources_absent=["convert_rules", "bf_process", "har_event_log"],
        auto_verify=True,
        classify_kind=str(classify.get("kind") or "") or None,
    )
    return {
        "schema": "arw.function_profile.v1",
        "identity": {
            "menu_name": menu_name,
            "object_name": object_name or menu_name,
            "form_id": form_id,
            "path": path,
        },
        "classify": classify,
        "structure": {
            "main_table": main_table,
            "entry_tables": entry_tables,
            "physical_table_ok": physical_table_ok,
            "tables_sampled": tables[:12],
        },
        "fields": fields,
        "ops": ops,
        "ops_coverage": "full",
        "business_flow": business_flow,
        "blurb": blurb,
        "human_gate": {
            "questions": human_gate_questions(
                str(classify.get("kind") or "unknown"),
                menu_name=menu_name,
                object_name=object_name or menu_name,
            )
        },
        "provenance": {
            "sources": [
                "sql:T_META_OBJECTTYPE",
                "sql:T_META_OBJECTTYPE_L",
                "xml:FKERNELXML",
            ],
            "extracted_at": datetime.now(timezone.utc).isoformat(),
            "note": "确定性抽取+规则分类+业务流；非外部 LLM",
        },
    }


__all__ = [
    "build_profile",
    "extract_tables",
    "extract_ops",
    "classify_kind",
    "build_blurb",
    "build_business_flow",
]

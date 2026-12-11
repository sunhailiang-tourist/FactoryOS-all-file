# -*- coding: utf-8 -*-
"""
WebAPI 抓取结果 → FoxAPI 风格目录（通用，无厂商文案）。

作用：把 OpenAPI / 业务对象元数据 / 普通 JSON 归一成可折叠列表合同。
业务关联：鉴权轨与公开轨只要产出可解析 JSON 均可调用；字段解释尽量保留爬取原文。
上游：connect_auth_fetch · prior_library（公开轨）。
下游：preview.webapi_catalog · 前端 WebApiFoxPreview。
"""
from __future__ import annotations

from typing import Any, Callable

# 扩展钩子：追加 detect/normalize 对即可（有序）
Normalizer = tuple[str, Callable[[Any], bool], Callable[[Any, str], list[dict[str, Any]]]]
CATALOG_NORMALIZERS: list[Normalizer] = []  # 运行时由 build 内置检测器 + 本列表


def _loc_name(value: Any) -> str:
    """Name: [{Key,Value}] / str / dict → 展示名。"""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        for it in value:
            if isinstance(it, dict) and it.get("Value") is not None:
                return str(it.get("Value")).strip()
            if isinstance(it, str) and it.strip():
                return it.strip()
        return ""
    if isinstance(value, dict):
        if value.get("Value") is not None:
            return str(value.get("Value")).strip()
        if value.get("name") is not None:
            return str(value.get("name")).strip()
    return str(value).strip()


def _field_from_meta(f: dict[str, Any]) -> dict[str, Any]:
    """单字段元数据 → 目录字段（含完整解释串）。"""
    key = str(f.get("Key") or f.get("name") or f.get("FieldName") or f.get("PropertyName") or "")
    label = _loc_name(f.get("Name") or f.get("title") or f.get("description") or key)
    ftype = f.get("FieldType")
    if ftype is None:
        ftype = f.get("type") or f.get("ElementType") or ""
    required = f.get("MustInput") in (1, "1", True) or f.get("required") is True
    parts: list[str] = []
    for k in (
        "FieldName",
        "PropertyName",
        "EntityKey",
        "TableName",
        "ElementType",
        "FieldType",
        "LookUpObjectFormId",
        "EnumObjectId",
        "DefValue",
    ):
        v = f.get(k)
        if v is None or v == "" or v is False:
            continue
        parts.append(f"{k}={v}")
    extends = f.get("Extends")
    if isinstance(extends, list) and extends:
        enums = []
        for e in extends[:40]:
            if not isinstance(e, dict):
                continue
            enums.append(f"{e.get('Value')}={e.get('Caption') or e.get('Name') or ''}")
        if enums:
            parts.append("枚举:" + ",".join(enums))
    for flag in ("IsViewVisible", "IsEditVisible", "IsNewVisible", "IsNewLock"):
        if flag in f:
            parts.append(f"{flag}={f.get(flag)}")
    return {
        "name": key or label,
        "label": label or key,
        "type": str(ftype),
        "required": bool(required),
        "description": " · ".join(parts),
        "children": [],
    }


def _fields_from_entries(entries: list[Any]) -> list[dict[str, Any]]:
    """
    Entrys[] → 目录节点。保持源数组顺序与平铺关系（不把 Operation 拆成接口）。
    若条目带 ParentKey/ParentEntryKey 且父键存在，则挂到父 Entry 下（仍不发明源中没有的边）。
    """
    prepared: list[tuple[str, dict[str, Any]]] = []
    by_key: dict[str, dict[str, Any]] = {}
    for ent in entries:
        if not isinstance(ent, dict):
            continue
        ent_key = str(ent.get("Key") or ent.get("EntryName") or "")
        ent_label = _loc_name(ent.get("Name")) or ent_key
        fields = ent.get("Fields") or ent.get("fields") or []
        if not isinstance(fields, list):
            fields = []
        field_children = [_field_from_meta(f) for f in fields if isinstance(f, dict)]
        parent = str(
            ent.get("ParentKey")
            or ent.get("ParentEntryKey")
            or ent.get("ParentEntryId")
            or ""
        ).strip()
        desc_parts = [
            f"{k}={ent.get(k)}"
            for k in (
                "TableName",
                "EntryName",
                "EntryPkFieldName",
                "EntityType",
                "ParentKey",
                "ParentEntryKey",
            )
            if ent.get(k) not in (None, "")
        ]
        node = {
            "name": ent_key or ent_label or f"entry_{len(prepared)}",
            "label": ent_label or ent_key,
            "type": "entry",
            "required": False,
            "description": " · ".join(desc_parts),
            "children": field_children,
        }
        prepared.append((parent, node))
        if ent_key:
            by_key[ent_key] = node

    roots: list[dict[str, Any]] = []
    for parent, node in prepared:
        if parent and parent in by_key and by_key[parent] is not node:
            # 子 Entry 与父 Fields 并列挂在父 children 下（源里是父子 Entry，非字段）
            by_key[parent]["children"].append(node)
        else:
            roots.append(node)
    return roots


def _operations_nodes(ops: Any) -> list[dict[str, Any]]:
    """Operations[] → 叶子节点列表（操作名，不是 HTTP 接口）。"""
    out: list[dict[str, Any]] = []
    if not isinstance(ops, list):
        return out
    for op in ops:
        if not isinstance(op, dict):
            continue
        number = str(op.get("OperationNumber") or op.get("Id") or op.get("Key") or "")
        summary = _loc_name(op.get("OperationName") or op.get("Name") or op.get("summary"))
        out.append(
            {
                "name": number or summary or f"op_{len(out)}",
                "label": summary or number,
                "type": "operation",
                "required": False,
                "description": " · ".join(
                    f"{k}={op.get(k)}"
                    for k in ("OperationNumber", "Id", "Key", "OperationType")
                    if op.get(k) not in (None, "")
                ),
                "children": [],
            }
        )
    return out


def _from_business_object(
    nrd: dict[str, Any], *, source: str = "", title: str = ""
) -> list[dict[str, Any]]:
    """
    NeedReturnData → 目录可浏览列表：
    1) 首条：整包元数据树（真实 HTTP：QueryBusinessInfo 等）
    2) 随后：每个 Operations[] 一项，可点开观测 Entrys 字段
       （标注为「操作」非独立 HTTP；字段树共用，不翻倍卡死）
    Entrys 内部层级仍按源 JSON（含 ParentKey）。
    """
    form_id = str(nrd.get("Id") or nrd.get("FormId") or "object")
    form_name = _loc_name(nrd.get("Name")) or form_id
    entry_nodes = _fields_from_entries(list(nrd.get("Entrys") or []))
    op_nodes = _operations_nodes(nrd.get("Operations"))
    group = f"{form_name}（{form_id}）"
    display_meta = title.strip() or f"{form_name}·元数据"

    nrd_children: list[dict[str, Any]] = []
    if op_nodes:
        nrd_children.append(
            {
                "name": "Operations",
                "label": "操作列表",
                "type": "group",
                "required": False,
                "description": f"{len(op_nodes)} 个操作（源字段 Operations[]）",
                "children": op_nodes,
            }
        )
    if entry_nodes:
        nrd_children.append(
            {
                "name": "Entrys",
                "label": "实体/分录",
                "type": "group",
                "required": False,
                "description": f"{len(entry_nodes)} 个实体（源字段 Entrys[]，顺序与源一致）",
                "children": entry_nodes,
            }
        )

    response_tree = [
        {
            "name": "NeedReturnData",
            "label": form_name,
            "type": "object",
            "required": False,
            "description": f"Id={form_id}" + (f" · Name={form_name}" if form_name != form_id else ""),
            "children": nrd_children,
        }
    ]
    meta_request = [
        {
            "name": "parameters[0].FormId",
            "label": "FormId",
            "type": "string",
            "required": True,
            "description": f"本包业务对象 Id={form_id}",
            "children": [],
        }
    ]

    apis: list[dict[str, Any]] = [
        {
            "id": form_id,
            "name": display_meta,
            "summary": f"{form_name}（{form_id}）· 业务对象元数据（整包）",
            "group": group,
            "method": "POST",
            "path": source or "",
            "kind": "business_meta",
            "request_fields": meta_request,
            "response_fields": response_tree,
            "fields_shared": False,
            "source_shape": "business_meta.NeedReturnData",
        }
    ]

    ops = nrd.get("Operations") or []
    if isinstance(ops, list):
        for i, op in enumerate(ops):
            if not isinstance(op, dict):
                continue
            number = str(op.get("OperationNumber") or op.get("Id") or op.get("Key") or "")
            summary = _loc_name(op.get("OperationName") or op.get("Name") or op.get("summary"))
            op_id = number or summary or f"op_{i}"
            apis.append(
                {
                    "id": f"{form_id}.{op_id}",
                    "name": op_id,
                    "summary": summary or f"{form_name} · {op_id}",
                    "group": group,
                    "method": "操作",
                    "path": source or "",
                    "kind": "form_operation",
                    "request_fields": entry_nodes,
                    "response_fields": [],
                    "fields_shared": True,
                    "source_shape": "business_meta.Operations[]",
                    "form_id": form_id,
                    "operation_number": op_id,
                }
            )
    return apis


def _schema_properties_to_fields(schema: dict[str, Any], *, required: set[str] | None = None) -> list[dict[str, Any]]:
    required = required or set(schema.get("required") or [])
    props = schema.get("properties")
    if not isinstance(props, dict):
        return []
    out: list[dict[str, Any]] = []
    for name, spec in props.items():
        if not isinstance(spec, dict):
            spec = {"type": str(type(spec).__name__)}
        children = []
        if isinstance(spec.get("properties"), dict):
            children = _schema_properties_to_fields(spec)
        elif isinstance(spec.get("items"), dict) and isinstance(spec["items"].get("properties"), dict):
            children = _schema_properties_to_fields(spec["items"])
        out.append(
            {
                "name": name,
                "label": str(spec.get("title") or name),
                "type": str(spec.get("type") or spec.get("$ref") or ""),
                "required": name in required,
                "description": str(spec.get("description") or ""),
                "children": children,
            }
        )
    return out


def _from_openapi(spec: dict[str, Any]) -> list[dict[str, Any]]:
    paths = spec.get("paths")
    if not isinstance(paths, dict):
        return []
    apis: list[dict[str, Any]] = []
    for path, item in paths.items():
        if not isinstance(item, dict):
            continue
        for method, op in item.items():
            if method.startswith("x-") or not isinstance(op, dict):
                continue
            if method.lower() not in {
                "get",
                "post",
                "put",
                "patch",
                "delete",
                "head",
                "options",
            }:
                continue
            name = str(op.get("operationId") or f"{method.upper()} {path}")
            summary = str(op.get("summary") or op.get("description") or name)
            req_fields: list[dict[str, Any]] = []
            for p in op.get("parameters") or []:
                if not isinstance(p, dict):
                    continue
                schema = p.get("schema") if isinstance(p.get("schema"), dict) else {}
                req_fields.append(
                    {
                        "name": str(p.get("name") or ""),
                        "label": str(p.get("name") or ""),
                        "type": str(schema.get("type") or p.get("in") or ""),
                        "required": bool(p.get("required")),
                        "description": str(p.get("description") or ""),
                        "children": [],
                    }
                )
            rb = op.get("requestBody")
            if isinstance(rb, dict):
                content = rb.get("content") if isinstance(rb.get("content"), dict) else {}
                for _ctype, media in content.items():
                    if isinstance(media, dict) and isinstance(media.get("schema"), dict):
                        req_fields.extend(_schema_properties_to_fields(media["schema"]))
                        break
            resp_fields: list[dict[str, Any]] = []
            responses = op.get("responses") if isinstance(op.get("responses"), dict) else {}
            for code in ("200", "201", "default"):
                r = responses.get(code)
                if not isinstance(r, dict):
                    continue
                content = r.get("content") if isinstance(r.get("content"), dict) else {}
                for _ctype, media in content.items():
                    if isinstance(media, dict) and isinstance(media.get("schema"), dict):
                        resp_fields = _schema_properties_to_fields(media["schema"])
                        break
                if resp_fields:
                    break
                desc = str(r.get("description") or "")
                if desc:
                    resp_fields = [
                        {
                            "name": code,
                            "label": code,
                            "type": "response",
                            "required": False,
                            "description": desc,
                            "children": [],
                        }
                    ]
                    break
            apis.append(
                {
                    "id": name,
                    "name": name,
                    "summary": summary,
                    "group": str((op.get("tags") or ["default"])[0] if op.get("tags") else "default"),
                    "method": method.upper(),
                    "path": str(path),
                    "request_fields": req_fields,
                    "response_fields": resp_fields,
                }
            )
    return apis


def _walk_for_business(obj: Any) -> dict[str, Any] | None:
    if isinstance(obj, dict):
        if isinstance(obj.get("Entrys"), list) and (obj.get("Id") or obj.get("FormId")):
            return obj
        nrd = obj.get("NeedReturnData")
        if isinstance(nrd, dict) and isinstance(nrd.get("Entrys"), list):
            return nrd
        res = obj.get("Result")
        if isinstance(res, dict):
            found = _walk_for_business(res)
            if found:
                return found
        for v in obj.values():
            found = _walk_for_business(v)
            if found:
                return found
    return None


# fallback 树展开上限：保层级、防卡死
_FALLBACK_MAX_DEPTH = 12
_FALLBACK_MAX_CHILDREN = 80
_FALLBACK_MAX_STR = 240


def _scalar_preview(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    s = str(value)
    if len(s) > _FALLBACK_MAX_STR:
        return s[:_FALLBACK_MAX_STR] + "…"
    return s


def _json_value_to_node(name: str, value: Any, *, depth: int) -> dict[str, Any]:
    """
    任意 JSON 值 → 目录节点；键名/下标与源一致，不改写业务语义。
    depth 超限或子节点过多时截断并在 description 标明。
    """
    if isinstance(value, dict):
        if depth >= _FALLBACK_MAX_DEPTH:
            return {
                "name": name,
                "label": name,
                "type": "object",
                "required": False,
                "description": f"已截断（深度≥{_FALLBACK_MAX_DEPTH}）· keys={len(value)}",
                "children": [],
            }
        keys = list(value.keys())
        truncated = len(keys) > _FALLBACK_MAX_CHILDREN
        use_keys = keys[:_FALLBACK_MAX_CHILDREN]
        children = [_json_value_to_node(str(k), value[k], depth=depth + 1) for k in use_keys]
        if truncated:
            children.append(
                {
                    "name": "…",
                    "label": "已截断",
                    "type": "truncated",
                    "required": False,
                    "description": f"另有 {len(keys) - _FALLBACK_MAX_CHILDREN} 个键未展开",
                    "children": [],
                }
            )
        return {
            "name": name,
            "label": name,
            "type": "object",
            "required": False,
            "description": f"{len(keys)} 键",
            "children": children,
        }
    if isinstance(value, list):
        if depth >= _FALLBACK_MAX_DEPTH:
            return {
                "name": name,
                "label": name,
                "type": "array",
                "required": False,
                "description": f"已截断（深度≥{_FALLBACK_MAX_DEPTH}）· len={len(value)}",
                "children": [],
            }
        truncated = len(value) > _FALLBACK_MAX_CHILDREN
        use_items = value[:_FALLBACK_MAX_CHILDREN]
        children = [
            _json_value_to_node(f"[{i}]", it, depth=depth + 1) for i, it in enumerate(use_items)
        ]
        if truncated:
            children.append(
                {
                    "name": "…",
                    "label": "已截断",
                    "type": "truncated",
                    "required": False,
                    "description": f"另有 {len(value) - _FALLBACK_MAX_CHILDREN} 项未展开",
                    "children": [],
                }
            )
        return {
            "name": name,
            "label": name,
            "type": "array",
            "required": False,
            "description": f"{len(value)} 项",
            "children": children,
        }
    # 标量：叶子，description=原值预览
    tname = type(value).__name__ if value is not None else "null"
    return {
        "name": name,
        "label": name,
        "type": tname,
        "required": False,
        "description": _scalar_preview(value),
        "children": [],
    }


def _from_fallback_json(
    data: Any, *, source: str = "", title: str = "", api_index: int = 0
) -> dict[str, Any]:
    """非 OpenAPI / 非 business_meta：整包一条目录，response 树=源 JSON 层级。"""
    root_name = "body"
    tree = _json_value_to_node(root_name, data, depth=0)
    return {
        "id": title or source or f"api_{api_index}",
        "name": title or source or "API",
        "summary": title or "抓取 JSON（原层级）",
        "group": "fallback",
        "method": "POST",
        "path": source,
        "request_fields": [],
        "response_fields": [tree],
        "fields_shared": False,
        "source_shape": "fallback.json_tree",
    }


def build_webapi_catalog(
    payloads: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    功能：多段抓取 payload → Fox 目录合同。
    payloads 项：{title?, source?, data: dict|list|str}
    三轨一律保留可表达的源层级：openapi / business_meta / fallback JSON 树。
    """
    apis: list[dict[str, Any]] = []
    for item in payloads:
        if not isinstance(item, dict):
            continue
        data = item.get("data")
        source = str(item.get("source") or "")
        title = str(item.get("title") or "")
        if isinstance(data, str):
            try:
                import json

                data = json.loads(data)
            except Exception:  # noqa: BLE001
                continue
        if isinstance(data, dict) and (
            isinstance(data.get("paths"), dict) or data.get("openapi") or data.get("swagger")
        ):
            apis.extend(_from_openapi(data))
            continue
        if isinstance(data, dict):
            biz = _walk_for_business(data)
            if biz:
                apis.extend(_from_business_object(biz, source=source, title=title))
                continue
        if isinstance(data, (dict, list)):
            apis.append(
                _from_fallback_json(data, source=source, title=title, api_index=len(apis))
            )
            continue
    # 去重 id
    seen: set[str] = set()
    uniq: list[dict[str, Any]] = []
    for a in apis:
        aid = str(a.get("id") or "")
        if aid in seen:
            aid = f"{aid}_{len(uniq)}"
            a = {**a, "id": aid}
        seen.add(aid)
        uniq.append(a)
    return {
        "version": 1,
        "style": "foxapi",
        "api_count": len(uniq),
        "apis": uniq,
    }

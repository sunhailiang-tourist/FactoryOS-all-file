# -*- coding: utf-8 -*-
"""WebAPI Fox 目录归一化单测 — 可浏览列表 + 源层级可观测。"""
from __future__ import annotations


def test_business_object_lists_ops_for_browse():
    """整包元数据 1 条 + 每个 Operation 可点开；字段树共用不翻倍。"""
    from app.features.projects.webapi_catalog import build_webapi_catalog

    nrd = {
        "Id": "BD_DEMO",
        "Name": [{"Key": 2052, "Value": "演示对象"}],
        "Operations": [
            {
                "OperationNumber": "View",
                "OperationName": [{"Key": 2052, "Value": "查看"}],
            },
            {
                "OperationNumber": "SwitchOrg",
                "OperationName": [{"Key": 2052, "Value": "切换组织"}],
            },
        ],
        "Entrys": [
            {
                "Key": "FBillHead",
                "Name": [{"Key": 2052, "Value": "单据头"}],
                "TableName": "T_DEMO",
                "Fields": [
                    {
                        "Key": "FNumber",
                        "Name": [{"Key": 2052, "Value": "编码"}],
                        "FieldName": "FNUMBER",
                        "PropertyName": "Number",
                        "FieldType": 1,
                        "MustInput": 1,
                    }
                ],
            },
            {
                "Key": "FSubHead",
                "Name": [{"Key": 2052, "Value": "子头"}],
                "ParentKey": "FBillHead",
                "Fields": [
                    {
                        "Key": "FSub",
                        "Name": [{"Key": 2052, "Value": "子字段"}],
                        "FieldType": 1,
                    }
                ],
            },
        ],
    }
    cat = build_webapi_catalog(
        [
            {
                "title": "业务对象·演示",
                "source": "http://x/QueryBusinessInfo.common.kdsvc",
                "data": {"Result": {"NeedReturnData": nrd}},
            }
        ]
    )
    assert cat["style"] == "foxapi"
    assert cat["api_count"] == 3  # 整包 + View + SwitchOrg
    meta, view, switch = cat["apis"]
    assert meta["kind"] == "business_meta"
    assert meta["name"] == "业务对象·演示"
    assert meta["response_fields"][0]["name"] == "NeedReturnData"
    assert view["kind"] == "form_operation"
    assert view["method"] == "操作"
    assert view["name"] == "View"
    assert view["summary"] == "查看"
    assert view.get("fields_shared") is True
    assert view["response_fields"] == []
    assert view["request_fields"][0]["name"] == "FBillHead"
    assert "FieldName=FNUMBER" in view["request_fields"][0]["children"][0]["description"]
    # ParentKey 挂到父 Entry
    assert view["request_fields"][0]["children"][-1]["name"] == "FSubHead"
    assert switch["name"] == "SwitchOrg"
    assert switch["summary"] == "切换组织"


def test_openapi_paths():
    from app.features.projects.webapi_catalog import build_webapi_catalog

    cat = build_webapi_catalog(
        [
            {
                "data": {
                    "openapi": "3.0.0",
                    "paths": {
                        "/ping": {
                            "get": {
                                "operationId": "ping",
                                "summary": "探活",
                                "responses": {"200": {"description": "ok"}},
                            }
                        }
                    },
                }
            }
        ]
    )
    assert cat["api_count"] == 1
    assert cat["apis"][0]["name"] == "ping"
    assert cat["apis"][0]["summary"] == "探活"
    assert cat["apis"][0]["method"] == "GET"


def test_fallback_preserves_json_tree():
    """非 openapi/business_meta：按源键层级展开，不收成「见原文」。"""
    from app.features.projects.webapi_catalog import build_webapi_catalog

    cat = build_webapi_catalog(
        [
            {
                "title": "杂项包",
                "source": "http://x/misc.json",
                "data": {
                    "meta": {"ok": True, "code": 0},
                    "items": [{"id": 1, "name": "a"}, {"id": 2, "name": "b"}],
                },
            }
        ]
    )
    assert cat["api_count"] == 1
    api = cat["apis"][0]
    assert api.get("source_shape") == "fallback.json_tree"
    body = api["response_fields"][0]
    assert body["name"] == "body"
    kids = {c["name"]: c for c in body["children"]}
    assert "meta" in kids and "items" in kids
    assert kids["meta"]["children"][0]["name"] == "ok"
    assert kids["meta"]["children"][0]["description"] == "true"
    assert kids["items"]["children"][0]["name"] == "[0]"
    assert kids["items"]["children"][0]["children"][0]["name"] == "id"
    assert kids["items"]["children"][0]["children"][0]["description"] == "1"


def test_fallback_list_root():
    from app.features.projects.webapi_catalog import build_webapi_catalog

    cat = build_webapi_catalog([{"title": "数组根", "data": [10, {"x": 1}]}])
    assert cat["api_count"] == 1
    body = cat["apis"][0]["response_fields"][0]
    assert body["type"] == "array"
    assert body["children"][0]["description"] == "10"
    assert body["children"][1]["children"][0]["name"] == "x"

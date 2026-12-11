"""
R5 功能 CT：schema 金样、生成过闸、注释门禁 G_DOC、投影漂移必红。
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from app.features.projects.capability_ct import (
    CT_FILENAME,
    ct_schema_path,
    validate_capability_ct,
    write_capability_ct,
)
from app.features.projects.r5_code_package import write_mvc_code_package
from jsonschema import Draft202012Validator


def test_ct_schema_and_example_valid():
    schema = json.loads(ct_schema_path().read_text(encoding="utf-8"))
    assert schema["properties"]["schema_version"]["const"] == "1.2.0"
    Draft202012Validator.check_schema(schema)
    root = ct_schema_path().parent
    ex = json.loads((root / "capability.ct.example.bd_operator.json").read_text(encoding="utf-8"))
    errs = list(Draft202012Validator(schema).iter_errors(ex))
    assert errs == [], errs[:3]


def test_write_mvc_emits_ct_and_passes_integrity():
    td = Path(tempfile.mkdtemp()) / "代码包"
    gold = [
        {"FNumber": "A001", "FName": "张三"},
        {"FNumber": "A002", "FName": "李四"},
    ]
    out = write_mvc_code_package(
        td,
        form_id="BD_OPERATOR",
        field_keys=["FNumber", "FName"],
        capability_id="arw.lookup_bd_operator.bd_operator.testct01",
        gold_rows=gold,
        ownership={
            "project_name": "金蝶云星空",
            "module_name": "公共资料",
            "function_name": "业务员列表",
            "system_label": "金蝶云星空",
            "path": "项目组/金蝶云星空/系统模块/公共资料/业务员列表",
            "project_id": "p1",
            "node_id": "n1",
        },
        business_verb="lookup_bd_operator",
    )
    assert out and out["integrity"]["ok"] is True, out
    assert (td / CT_FILENAME).is_file()
    reg = json.loads((td / "register.json").read_text(encoding="utf-8"))
    assert reg["ct"] == CT_FILENAME
    ct = json.loads((td / CT_FILENAME).read_text(encoding="utf-8"))
    assert ct["status"] == "package_ready"
    assert ct["doc"]["schema_version"] == "1.2.0"
    assert ct["invoke_contract"]["mcp_projection"]["name"]


def test_g_doc_fails_when_doc_removed():
    td = Path(tempfile.mkdtemp()) / "代码包"
    write_mvc_code_package(
        td,
        form_id="BD_OPERATOR",
        field_keys=["FNumber", "FName"],
        capability_id="arw.test.ct.docfail",
        gold_rows=[{"FNumber": "A001", "FName": "张三"}],
        ownership={
            "project_name": "P",
            "module_name": "M",
            "function_name": "F",
            "path": "项目组/P/系统模块/M/F",
        },
        business_verb="lookup",
    )
    ct = json.loads((td / CT_FILENAME).read_text(encoding="utf-8"))
    ct.pop("doc", None)
    integrity = validate_capability_ct(td, ct, field_keys=["FNumber", "FName"])
    assert integrity["ok"] is False
    assert any(c["id"] == "G_DOC" and not c["ok"] for c in integrity["checks"])


def test_g_doc_fails_when_business_meaning_stripped():
    td = Path(tempfile.mkdtemp()) / "代码包"
    write_capability_ct(
        td,
        capability_id="arw.test.ct.fielddoc",
        form_id="BD_OPERATOR",
        field_keys=["FNumber", "FName"],
        gold_rows=[{"FNumber": "A001", "FName": "张三"}],
        ownership={
            "project_name": "P",
            "module_name": "M",
            "function_name": "F",
            "path": "项目组/P/系统模块/M/F",
        },
        business_verb="lookup",
    )
    # 造入口文件以免 G_TREE 先炸
    (td / "index.py").write_text("# stub\n", encoding="utf-8")
    (td / "scripts").mkdir(exist_ok=True)
    (td / "scripts" / "init_all.py").write_text("# stub\n", encoding="utf-8")
    (td / "scripts" / "self_check.py").write_text("# stub\n", encoding="utf-8")
    (td / "sql").mkdir(exist_ok=True)
    (td / "sql" / "001_schema.sql").write_text("--\n", encoding="utf-8")
    (td / "db" / "业务").mkdir(parents=True, exist_ok=True)
    (td / "db" / "业务" / "execute_bill_query.py").write_text("# stub\n", encoding="utf-8")

    ct = json.loads((td / CT_FILENAME).read_text(encoding="utf-8"))
    for f in ct["field_dictionary"]:
        f["business_meaning"] = "短"
    integrity = validate_capability_ct(td, ct, field_keys=["FNumber", "FName"])
    assert integrity["ok"] is False
    assert any(
        c["id"] == "G_DOC" and "field" in str(c.get("detail"))
        for c in integrity["checks"]
    )


def test_projection_drift_fails():
    td = Path(tempfile.mkdtemp()) / "代码包"
    write_mvc_code_package(
        td,
        form_id="BD_OPERATOR",
        field_keys=["FNumber", "FName"],
        capability_id="arw.test.ct.projdrift",
        gold_rows=[{"FNumber": "A001", "FName": "张三"}],
        ownership={
            "project_name": "P",
            "module_name": "M",
            "function_name": "F",
            "path": "项目组/P/系统模块/M/F",
        },
        business_verb="lookup",
    )
    ct = json.loads((td / CT_FILENAME).read_text(encoding="utf-8"))
    ct["invoke_contract"]["mcp_projection"]["inputSchema"] = {
        "type": "object",
        "properties": {"hack": {"type": "string"}},
        "additionalProperties": False,
    }
    integrity = validate_capability_ct(td, ct, field_keys=["FNumber", "FName"])
    assert integrity["ok"] is False
    assert any(c["id"] == "G_PROJ_INPUT" and not c["ok"] for c in integrity["checks"])

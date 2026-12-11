"""功能预核档案卡：确定性抽取与分类（无 LLM）。"""

from __future__ import annotations

from adapters.function_profile import build_profile, classify_kind, extract_fields, extract_tables


SAMPLE_XML = """
<Form>
  <HeadEntity>
    <TableName>T_BD_OPERATORGROUP</TableName>
    <Field Key="FNumber" Name="编码"/>
    <Field Key="FName" Name="名称"/>
  </HeadEntity>
  <EntryEntity>
    <TableName>T_BD_OPERATORGROUPENTRY</TableName>
  </EntryEntity>
  <FormOperation Id="Save" Name="保存"/>
  <FormOperation Id="Submit" Name="提交"/>
</Form>
"""


def test_extract_tables_and_fields():
    tables = extract_tables(SAMPLE_XML)
    assert "T_BD_OPERATORGROUP" in tables
    assert "T_BD_OPERATORGROUPENTRY" in tables
    fields = extract_fields(SAMPLE_XML)
    keys = {f["key"] for f in fields}
    assert "FNumber" in keys
    assert "FName" in keys


def test_classify_setting_and_list():
    s = classify_kind(menu_name="权限设置", form_id="BD_XXX", xml="")
    assert s["kind"] == "setting"
    r = classify_kind(menu_name="销售报表", form_id="RPT_1", xml="")
    assert r["kind"] == "report"
    b = classify_kind(menu_name="业务组列表", form_id="BD_OperatorGroup", xml=SAMPLE_XML)
    assert b["kind"] == "base_list"


def test_build_profile_blurb_grounded():
    p = build_profile(
        menu_name="业务组列表",
        path="/基础管理/业务组列表",
        form_id="BD_OperatorGroup",
        object_name="业务组",
        xml=SAMPLE_XML,
        main_table="T_BD_OPERATORGROUP",
        physical_table_ok=True,
    )
    assert p["schema"] == "arw.function_profile.v1"
    assert p["identity"]["form_id"] == "BD_OperatorGroup"
    assert p["structure"]["main_table"] == "T_BD_OPERATORGROUP"
    assert p["blurb"]["mode"] == "deterministic_template"
    assert "业务组" in p["blurb"]["text"]
    assert "T_BD_OPERATORGROUP" in p["blurb"]["text"]
    assert p["human_gate"]["questions"]
    assert any("【应答" in q for q in p["human_gate"]["questions"])
    assert "identity.object_name" in p["blurb"]["evidence_refs"]

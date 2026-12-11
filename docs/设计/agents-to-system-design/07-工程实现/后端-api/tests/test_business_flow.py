"""业务流：确定性构图 + 核查（零 LLM）。"""

from __future__ import annotations

from adapters.function_profile import build_profile, extract_ops
from adapters.function_profile.business_flow import (
    build_business_flow,
    is_injectable,
    verify_business_flow,
)

XML = """
<Form>
  <HeadEntity><TableName>T_DEMO</TableName></HeadEntity>
  <FormOperation Id="Save" Name="保存"/>
  <FormOperation Id="Submit" Name="提交"/>
  <FormOperation Id="Audit" Name="审核"/>
  <FormOperation Id="QueryStock" Name="库存查询"/>
</Form>
"""


# 金蝶云星空 FKERNELXML 实测（BD_OPERATOR 样例）：action + oid，无 Id/Name
XML_ACTION_OID = """
<Form>
  <HeadEntity><TableName>T_BD_OPERATOR</TableName></HeadEntity>
  <FormOperations>
    <FormOperation action="edit" oid="fd634ea0-ae95-4bdb-9102-83995d3dc534">
      <BeforeOpAlterInfo/>
    </FormOperation>
    <FormOperation action="save" oid="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"/>
    <FormOperation action="submit" oid="11111111-2222-3333-4444-555555555555"/>
    <FormOperation action="remove" oid="6558e58d-5324-4ead-93c3-4d73a68949bb"/>
  </FormOperations>
</Form>
"""

# 星空单据实测（SAL_QUOTATION）：外层 action=edit，真实动作在 ClassName 后缀
XML_PLUGIN_LIFECYCLE = """
<Form>
  <HeadEntity><TableName>T_SAL_QUOTATION</TableName></HeadEntity>
  <FormOperations>
    <FormOperation action="edit" oid="aaaaaaaa-1111-1111-1111-aaaaaaaaaaaa">
      <ServicePlugins><PlugIn ElementType="0">
        <ClassName>Kingdee.K3.SCM.App.Sal.ServicePlugIn.SalQuation.Save, Kingdee.K3.SCM.App.Sal.ServicePlugIn</ClassName>
      </PlugIn></ServicePlugins>
    </FormOperation>
    <FormOperation action="edit" oid="bbbbbbbb-2222-2222-2222-bbbbbbbbbbbb">
      <ServicePlugins><PlugIn ElementType="0">
        <ClassName>Kingdee.K3.SCM.App.Sal.ServicePlugIn.SalQuation.Submit, Kingdee.K3.SCM.App.Sal.ServicePlugIn</ClassName>
      </PlugIn></ServicePlugins>
    </FormOperation>
    <FormOperation action="edit" oid="cccccccc-3333-3333-3333-cccccccccccc">
      <ServicePlugins><PlugIn ElementType="0">
        <ClassName>Kingdee.K3.SCM.App.Sal.ServicePlugIn.SalQuation.Audit, Kingdee.K3.SCM.App.Sal.ServicePlugIn</ClassName>
      </PlugIn></ServicePlugins>
    </FormOperation>
    <FormOperation action="edit" oid="dddddddd-4444-4444-4444-dddddddddddd">
      <ServicePlugins><PlugIn ElementType="0">
        <ClassName>Kingdee.K3.SCM.App.Sal.ServicePlugIn.SalQuation.QuotationEdit, Kingdee.K3.SCM.App.Sal.ServicePlugIn</ClassName>
      </PlugIn></ServicePlugins>
    </FormOperation>
    <FormOperation action="remove" oid="eeeeeeee-5555-5555-5555-eeeeeeeeeeee"/>
  </FormOperations>
</Form>
"""


def test_extract_ops_full_not_capped_at_8():
    ops = extract_ops(XML, limit=None)
    ids = {o["id"] for o in ops}
    assert ids >= {"Save", "Submit", "Audit", "QueryStock"}


def test_extract_ops_action_oid_kingdee_style():
    """旧正则只认 Id/Name 会抽到 0；须兼容 action/oid（2026-10-22 实库 SNIP）。"""
    ops = extract_ops(XML_ACTION_OID, limit=None)
    ids = {o["id"] for o in ops}
    assert "Save" in ids
    assert "Submit" in ids
    # 纯 action=edit / action=remove 空壳不单列成「编辑」
    assert "Edit" not in ids
    flow = build_business_flow(ops, auto_verify=True)
    assert flow["coverage"] == "full"
    assert flow["shape"] == "linear"
    chain_ids = {n["id"] for n in flow["nodes"]}
    assert "op:Save" in chain_ids and "op:Submit" in chain_ids


def test_extract_ops_plugin_classname_lifecycle_linear():
    """单据外层 action=edit 时须从 ClassName 后缀抽出 Save/Submit/Audit 并连线性边。"""
    ops = extract_ops(XML_PLUGIN_LIFECYCLE, limit=None)
    ids = {o["id"] for o in ops}
    assert ids >= {"Save", "Submit", "Audit"}
    # QuotationEdit / 空 edit 壳不得被当成步骤
    assert "QuotationEdit" not in ids
    assert "Edit" not in ids
    flow = build_business_flow(ops, auto_verify=True)
    assert flow["shape"] == "linear"
    pairs = {(e["from"], e["to"]) for e in flow["edges"]}
    assert ("op:Save", "op:Submit") in pairs
    assert ("op:Submit", "op:Audit") in pairs
    assert is_injectable(flow)
    titles = [n["id"] for n in flow["nodes"]]
    assert titles.index("op:Save") < titles.index("op:Submit") < titles.index("op:Audit")
    assert "op:Edit" not in titles and "op:Delete" not in titles


def test_build_flow_lifecycle_edges_and_auto_verify():
    ops = extract_ops(XML, limit=None)
    flow = build_business_flow(ops, auto_verify=True)
    assert flow["schema"] == "arw.business_flow.v1"
    assert flow["coverage"] == "full"
    assert flow["shape"] == "linear"
    assert is_injectable(flow)
    pairs = {(e["from"], e["to"]) for e in flow["edges"]}
    assert ("op:Save", "op:Submit") in pairs
    assert ("op:Submit", "op:Audit") in pairs
    assert {n["id"] for n in flow["nodes"]} == {"op:Save", "op:Submit", "op:Audit"}
    assert {s["id"] for s in flow.get("side_ops") or []} == {"QueryStock"}


def test_list_ops_are_not_a_bill_chain():
    """业务员列表类：Edit/Save/Delete 无惯序边 → 不进主链、不可注入。"""
    ops = [
        {"id": "Save", "name": "Save"},
        {"id": "Edit", "name": "edit"},
        {"id": "Delete", "name": "Delete"},
    ]
    flow = build_business_flow(ops, auto_verify=True, classify_kind="base_list")
    assert flow["shape"] == "no_bill_flow"
    assert flow["nodes"] == []
    assert flow["edges"] == []
    assert {s["id"] for s in flow["side_ops"]} == {"Save", "Edit", "Delete"}
    assert flow["status"] == "draft"
    assert flow["verify"]["last_result"] == "pending"
    assert "confirmed_by" not in flow["verify"]
    assert not is_injectable(flow)


XML_MIND_LEAVES = """
<Form>
  <HeadEntity><TableName>T_BD_OPERATOR</TableName></HeadEntity>
  <FormOperations>
    <FormOperation action="edit" oid="fd634ea0-ae95-4bdb-9102-83995d3dc534">
      <ServicePlugins><PlugIn><ClassName>Kingdee.K3.SCM.App.Sal.ServicePlugIn.Operator.Save, Kingdee.K3.SCM.App.Sal.ServicePlugIn</ClassName></PlugIn></ServicePlugins>
    </FormOperation>
    <FormOperation action="edit" oid="ExportData"><OperationName>引出</OperationName></FormOperation>
    <FormOperation action="edit" oid="Export"><OperationName>导出</OperationName></FormOperation>
    <FormOperation><Id>NewEntry</Id><OperationName>新增分录单据体</OperationName></FormOperation>
    <FormOperation action="edit" oid="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"><BeforeOpAlterInfo/></FormOperation>
    <FormOperation action="remove" oid="6558e58d-5324-4ead-93c3-4d73a68949bb"/>
  </FormOperations>
</Form>
"""


def test_operation_name_leaves_are_not_a_fake_chain():
    """列表：中文操作名进并列叶子；空 edit 壳不出现；无提交审核则不可注入。"""
    ops = extract_ops(XML_MIND_LEAVES, limit=None)
    ids = {o["id"] for o in ops}
    names = {o["name"] for o in ops}
    assert "引出" in names and "导出" in names and "新增分录单据体" in names
    assert "保存" in names
    assert "Edit" not in ids
    flow = build_business_flow(ops, auto_verify=True, classify_kind="base_list")
    assert flow["shape"] == "no_bill_flow"
    assert flow["status"] == "draft"
    assert flow["verify"]["last_result"] == "pending"
    assert "confirmed_by" not in flow["verify"]
    assert flow["edges"] == []
    assert flow["nodes"] == []
    side_names = {s["name"] for s in flow["side_ops"]}
    assert {"引出", "导出", "新增分录单据体", "保存"} <= side_names
    assert not is_injectable(flow)
    checked = verify_business_flow(flow, ops=ops)
    assert checked["status"] == "not_applicable"
    assert checked["verify"]["reasons"] == ["no_bill_lifecycle"]
    assert not is_injectable(checked)


def test_named_side_op_stays_beside_lifecycle_chain():
    """有保存→提交时仍是链；引出与链起点并列，不进主链节点。"""
    xml = XML_PLUGIN_LIFECYCLE.replace(
        "</FormOperations>",
        '<FormOperation action="edit" oid="ExportData"><OperationName>引出</OperationName></FormOperation></FormOperations>',
    )
    ops = extract_ops(xml, limit=None)
    flow = build_business_flow(ops, auto_verify=True, classify_kind="base_list")
    assert flow["shape"] == "linear"
    assert is_injectable(flow)
    assert {n["id"] for n in flow["nodes"]} == {"op:Save", "op:Submit", "op:Audit"}
    assert "引出" in {s["name"] for s in flow["side_ops"]}


def test_list_named_but_lifecycle_edges_still_linear():
    """名称分类让位：只要有 Save→Submit 边，仍画线性主链。"""
    ops = [
        {"id": "Save", "name": "Save"},
        {"id": "Submit", "name": "Submit"},
        {"id": "Edit", "name": "edit"},
    ]
    flow = build_business_flow(ops, auto_verify=True, classify_kind="base_list")
    assert flow["shape"] == "linear"
    assert is_injectable(flow)
    assert {n["id"] for n in flow["nodes"]} == {"op:Save", "op:Submit"}


def test_verify_rejects_human_fake_node():
    ops = extract_ops(XML, limit=None)
    flow = build_business_flow(ops, auto_verify=False)
    flow["nodes"].append(
        {
            "id": "op:NotExist",
            "title": "捏造",
            "origin": "human",
            "evidence_refs": [],
        }
    )
    flow["status"] = "human_edited"
    out = verify_business_flow(flow, ops=ops)
    assert out["verify"]["last_result"] == "fail"
    assert out["status"] == "rejected"
    assert any("NotExist" in r or "human_node" in r for r in out["verify"]["reasons"])
    assert not is_injectable(out)


def test_heuristic_suggest_and_verify_human_description():
    from adapters.flow_suggest import suggest_from_description

    ops = extract_ops(XML, limit=None)
    sug = suggest_from_description("用户提交单据", ops)
    assert sug["engine"] == "heuristic_v1"
    ids = {c["op_id"] for c in sug["candidates"]}
    assert "Submit" in ids
    assert ids <= {o["id"] for o in ops}

    flow = build_business_flow(ops, auto_verify=False)
    flow["nodes"].append(
        {
            "id": "op:Human1",
            "title": "提交前确认",
            "user_description": "提交单据",
            "origin": "human",
            "evidence_refs": [],
        }
    )
    flow["status"] = "human_edited"
    flow["coverage"] = "full"
    # 核查确认：先意图匹配再规则校验（不预填 mapped_op_id）
    out = verify_business_flow(flow, ops=ops, match_intents=True)
    assert out["verify"]["last_result"] == "pass"
    human = next(n for n in out["nodes"] if n.get("origin") == "human")
    assert human.get("mapped_op_id") == "Submit"
    assert human.get("ai_suggestion", {}).get("engine") == "heuristic_v1"
    assert human.get("evidence_refs")
    assert human.get("id") == "op:Human1"  # 不与系统 op:Submit 撞车
    assert is_injectable(out)


def test_verify_human_ambiguous_description_fails():
    ops = extract_ops(XML, limit=None)
    flow = build_business_flow(ops, auto_verify=False)
    flow["nodes"].append(
        {
            "id": "op:Human2",
            "title": "保存并提交",
            "user_description": "保存并提交",
            "origin": "human",
            "evidence_refs": [],
        }
    )
    out = verify_business_flow(flow, ops=ops)
    assert out["verify"]["last_result"] == "fail"
    assert any("ambiguous" in r for r in out["verify"]["reasons"])


def test_verify_keeps_deleted_side_op_out():
    """删掉一项再核查：只核剩下的，不把删掉的加回。"""
    ops = extract_ops(XML_MIND_LEAVES, limit=None)
    flow = build_business_flow(ops, auto_verify=False, classify_kind="base_list")
    removed = flow["side_ops"].pop()
    out = verify_business_flow(flow, ops=ops)
    kept = {s["id"] for s in out["side_ops"]}
    assert removed["id"] not in kept
    assert out["status"] == "not_applicable"
    assert out["verify"]["reasons"] == ["no_bill_lifecycle"]
    assert out["verify"]["last_result"] == "pass"
    assert not is_injectable(out)


def test_verify_human_leaf_on_mind_map_matches_but_not_injectable():
    """并列图上加一个本叶真实操作名：对得上，仍不能注入。"""
    ops = extract_ops(XML_MIND_LEAVES, limit=None)
    flow = build_business_flow(ops, auto_verify=False, classify_kind="base_list")
    flow["nodes"] = [
        {
            "id": "op:Human1",
            "title": "引出",
            "user_description": "引出",
            "origin": "human",
            "evidence_refs": [],
        }
    ]
    flow["status"] = "human_edited"
    out = verify_business_flow(flow, ops=ops)
    human = next(n for n in out["nodes"] if n.get("origin") == "human")
    assert human.get("mapped_op_id") == "ExportData"
    assert out["status"] == "not_applicable"
    assert "no_bill_lifecycle" in out["verify"]["reasons"]
    assert out["status"] != "verified"
    assert not is_injectable(out)


def test_verify_human_leaf_unknown_name_fails():
    """加一个本叶没有的名字：失败，并指出这一项。"""
    ops = extract_ops(XML_MIND_LEAVES, limit=None)
    flow = build_business_flow(ops, auto_verify=False, classify_kind="base_list")
    flow["nodes"] = [
        {
            "id": "op:Human9",
            "title": "凭空造的功能",
            "user_description": "凭空造的功能",
            "origin": "human",
            "evidence_refs": [],
        }
    ]
    out = verify_business_flow(flow, ops=ops)
    assert out["verify"]["last_result"] == "fail"
    assert out["status"] == "rejected"
    assert any("凭空造的功能" in r or "Human9" in r for r in out["verify"]["reasons"])
    assert not is_injectable(out)


def test_verify_unknown_side_op_fails_even_on_linear_chain():
    """有单据顺序时，并列功能对不上，整次核查不通过。"""
    ops = extract_ops(XML, limit=None)
    flow = build_business_flow(ops, auto_verify=False)
    flow["side_ops"] = list(flow.get("side_ops") or []) + [{"id": "Ghost", "name": "鬼功能"}]
    out = verify_business_flow(flow, ops=ops)
    assert out["verify"]["last_result"] == "fail"
    assert out["status"] == "rejected"
    assert any("鬼功能" in r for r in out["verify"]["reasons"])
    assert not is_injectable(out)


def test_profile_includes_business_flow():
    p = build_profile(
        menu_name="销售订单",
        path="/销售/订单",
        form_id="SAL_SaleOrder",
        object_name="销售订单",
        xml=XML,
        main_table="T_DEMO",
        physical_table_ok=True,
    )
    assert "business_flow" in p
    assert p["ops_coverage"] == "full"
    assert is_injectable(p["business_flow"])

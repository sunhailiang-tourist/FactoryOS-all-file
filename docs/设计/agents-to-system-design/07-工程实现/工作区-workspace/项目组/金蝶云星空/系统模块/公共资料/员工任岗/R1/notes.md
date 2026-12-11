# 逆向叶 · 员工任岗

- project_id: `c4551af4-75ad-453d-9532-b06f4a4ed06d`
- node_id: `9a6a3801-efe9-45fc-b5dc-ef4c3d24b607`
- verb: `BD_NEWSTAFF`
- form_id: `BD_NEWSTAFF`
- path: `金蝶云星空/基础资料/公共资料/员工任岗`
- job_id: `0858ec7d-684d-4560-be8f-c61fe3fbc71b`
- started_at: 2026-11-17T07:52:13Z

## 闭环准入（来自待命 HITL）
- closed_loop: True
- confuse_with: 有 FormId；是否独立闭环请业务裁定后勾选

## 业务流（预核注入 · 非 LLM）
- 顺序：保存 → 提交 → 审核
- 并列功能：删除、反审核、人员详细信息、同步

## 待人补全
- [ ] 确认 authoritative FormId/API（禁止命名猜测）
- [ ] 绑定本链 HAR（若未自动命中）
- [ ] ≥2 组黄金输入/期望输出

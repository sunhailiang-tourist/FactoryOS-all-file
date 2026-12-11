# REA 平台升级策略草案（讨论 · 2026-11-10）

主轴：逆向结果（证据库存→契约→可复核单元/业务链），非单叶 CRUD。

## 实推演指纹

- A BD_OPERATOR ensure：S0 · openapi/sql miss · patch=0 · P-1b auth_failed · OpenAPI form_ops 全库仅 BD_MATERIAL×27
- B BD_MATERIAL 对照：proposals 42 → S1 · op_hints 27 · tables 14 · M1 patch 有 text、selector 全 null
- C scenario：无 text/sel/role → SKIP；有 text → 可构 scenario
- D 样例叶盘 status.json 单元态已清空（与执行文档清测试数据一致）；透析文档仍作历史产线行为真源
- Face：web_rea default on L0–L5 · vendor="" · LOCKED 46 · warehouse bundle file_count=5978

## 一步到位目标态

`Gap Ledger → Capture Plan(一动作一观测) → Web-REA 双轨 → per-op binding/gold → 流 verify → R5 全量|切片显式结案`

## Agent 增强

1. gap_ledger（缺口账本） 2. capture_plan 3. catalog 缺口诚实 + 观察回写提案 4. 流草稿仍须人 verify 5. 禁 path 进 binding

## REA 优化

1. 按 plan 逐 op scenario+独立 HAR 2. 绑定只从活证投影 3. 被动/主动分栏验收 4. vendor 可选 5. L5≤已确认 capture

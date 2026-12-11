# 决策勘误：阶段 1 双子步（1a / 1b）

- **日期**：2026-07-07
- **触发**：阶段 1 STU pytest + `gate delivery` 绿后，主流程未区分「API 验收盘」与「Studio UI 联调」，易误判可开阶段 2 h5-worker。
- **真源**：[PLATFORM-FIRST-EXECUTION-STRATEGY.md](../../.cursor/factoryos/PLATFORM-FIRST-EXECUTION-STRATEGY.md) **v1.1.0** · [18-基座文档一致性矩阵](../../docs/准备/2026-06-16/18-基座文档一致性矩阵.md) **D16**

## 锁死主流程

```text
1a STU-API（server pytest）  ✅ 2026-07-07
1b STU-UI（web-admin 真 API）  ← 当前 · 仍属平台
2  UX-001（h5-worker）         须 1a+1b 绿
3  哈森项目验证
```

## 已同步文档

| 文档 | 变更 |
|------|------|
| `PLATFORM-FIRST-EXECUTION-STRATEGY.md` | v1.1.0 · §一/§二/§四 P6/P7 · §五 清单 |
| `14-一年冲刺路线图.md` | v1.2.1 · §〇 · §6.1.1/6.1.2 |
| `18-基座文档一致性矩阵.md` | v1.1.5 · D16 |
| `docs/文档/索引.md` | 主流程一行 |
| `能力-模块包-模块追溯矩阵.md` | Studio 行去「Gate0后并行」 |
| `plan-web-admin-profile-autonomy.md` | §4 联调 = 1b |
| `workflow_state.md` | `current_stage: 1b_stu_ui` |

## 仍待扫尾的次级文档（非执行依据）

`03-锁定实施策略.md` · `09-三年路线图.md` · `FactoryOS完整架构设计.md` 等仍含历史「并行」字样；冲突时以 PLATFORM-FIRST v1.1.0 为准。

# PM AC 草案：双灯塔私有化 MVP（2026-11）

- **日期**：2026-07-23
- **口令**：`【PM模式启动】`
- **用途**：供 Dev 誊入 `plan-*.md` §AC 对账表；**不替代** `gate plan` / 正式验收套件

## 1. 验收套件映射

| 草案 ID | 标题 | 映射正式 AC | 套件 | 验证思路 |
|---------|------|-------------|------|----------|
| PM-AC-01 | Silo 私有化栈可安装 | 运维 Runbook · ADR-007 | BASE+运维 | 脚本安装 API+PG+Redis；健康检查绿；App≠DB 同机 |
| PM-AC-02 | Edge 出站接通私网 ERP | Edge-Agent 规格 | MVP/STU | Connect 步显示 Edge online；只读 QUERY_WO 成功 |
| PM-AC-03 | Studio 零仓库 Path A 接入 | STU-01～07 | STU | 浏览器走完六步；Registry 有 mapping；无 Git 操作 |
| PM-AC-04 | Graph Freeze 上屏可审计 | STU-05 · G-FREEZE | STU | business_owner freeze；Audit 有事件；未 freeze 禁 L2 |
| PM-AC-05 | Shadow≥14d 不落账 | A-05 · Shadow 规格 | MVP | simulated；ERP 数量不变；看板显示天数 |
| PM-AC-06 | 开写双签解锁生产写 | STU-04 · G-WRITE-APPROVE | STU/MVP | admin+owner 双签后 `write_approved`；此前按钮锁定 |
| PM-AC-07 | 工人钉钉 30s 报工 | UX T-01 · A-06 | UX/MVP | H5 主路径；P50≤30s；待办可达主管 |
| PM-AC-08 | 主管确认后才写 ERP | UX H-* · A-02 | UX/MVP | 未确认无 Connector.write；确认后 Execution success |
| PM-AC-09 | ERP 对账零 unexplained drift | A-03 · K-01 | MVP | reconciliation.run vs ERP；一致或告警可解释 |
| PM-AC-10 | 24h 内 Revert 演示 | A-04 | MVP | WORK_REPORT_REVERT；ERP 数量恢复；Evidence 可追 |
| PM-AC-11 | 财务可导出全链路审计 | M-02 | MVP | audit/events 按工单过滤导出 |
| PM-AC-12 | Package 支撑第二家 import | STU-07 · P-01～03 | STU | 灯塔 A export → 灯塔 B import → Prove 可跑 |
| PM-AC-13 | 登录 V4 + 五域 IA | UX/PRD | UX | 私有化底注；侧栏五域；无废止旧 IA |
| PM-AC-14 | H-04 无过早成功叙事 | PRD H-04 | UX | 成功页仅「待主管」；无「ERP/Connector 已成功」 |
| PM-AC-15 | 凭证无明文 | STU-11 | STU | 仅 secrets_ref |
| PM-AC-16 | 负向：Agent/绕过不可写 | N-01 · R-01 | BASE | 直调 connector/绕过 execution → 拒绝 |

## 2. 人审 Gate 覆盖

| Gate | 本草案是否覆盖 | UI 动作 + Audit |
|------|----------------|-----------------|
| G-FREEZE | ✅ PM-AC-04 | Studio Freeze + Graph freeze API + Audit |
| G-SHADOW | ✅ PM-AC-05 | tenant.shadow_mode=true；Prove/Shadow 看板 |
| G-WRITE-APPROVE | ✅ PM-AC-06 | 双签 UI + `integration.write_approved` |

顺序必须：`G-FREEZE → G-SHADOW → G-WRITE-APPROVE`

## 3. 红线触点（负向）

| 红线 | 本草案负向点 |
|------|--------------|
| R-01 Agent 禁直写 | PM-AC-16 |
| R-02/未 freeze 禁 L2 | PM-AC-04 |
| R- 自动财务 | 范围外：验收不得出现自动过账用例为 P0 |
| R- 改 YAML 实施 | PM-AC-03 负向：实施路径不得依赖改仓库 |
| R- AI 自动 freeze | Freeze 必须人工 UI；无自动 freeze API 暴露给业务 |

## 4. 双灯塔分叉验收

| 对象 | 必过草案 | 11 月推荐结案态 |
|------|----------|-----------------|
| 灯塔 A | PM-AC-01～16 全过 | D1 书面签字 + Package v1 |
| 灯塔 B | PM-AC-01/02/03/05/06/07～12（可复用 A 的 Graph 差量） | import 成功 + Shadow 达标；冲刺则同 A 全过 |

## 5. 移交 Dev 备注

- **plan 建议 Step 切分**（示意，须用户 `确认规划` 后生效）：
  1. 私有化安装包 + Runbook + 健康检查  
  2. STU-UI 收口（若 1b 未绿）  
  3. `conn-dingtalk` + Edge  
  4. h5-worker UX 主路径  
  5. 灯塔 A 真实 Connector 映射 + Shadow  
  6. 开写 + UAT + Package  
  7. 灯塔 B import 复制  
- **禁止项**：传统 OA Pack、自动财务、跳过 Shadow、单机 App+PG、废止 IA/六步名、H-04 成功话术  
- **材料**：两厂 ERP 厂商/版本/是否私网、IM 选型、11 月目标档（推荐/冲刺）须写入 materials 后再 `gate materials`

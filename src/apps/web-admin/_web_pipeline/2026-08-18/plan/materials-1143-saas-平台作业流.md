# materials-1143-saas-平台作业流

> 新功能 · 阶段 1b 配置平面：登录分端 + 平台作业流驾驶舱  
> 用户确认 `材料已齐` 后：  
> `./scripts/web_gate materials --materials _web_pipeline/2026-08-18/plan/materials-1143-saas-平台作业流.md`

## 1. 功能需求文案

### 目标

SaaS 平台管理人员（= 实施）对当前已接系统走完：

**接入（API 识别）→ 管理（业务链路 / 影子）→ 沉淀（数字资产 Pack）→ 复用（Import）→ 进入客户（该租户工作台操作）**

登录只两档：

- **平台管理**：作业流首页（五域侧栏名不改）
- **租户企业**：运行面；无 Studio / 无 Pack 复用 / 无开通租户

进入客户 = 去该租户岗位干活，不是只读参观。  
进销存 / 财务 / 行政模块本轮不做。不写 H5。不改 Studio 六步名。

### 可测验收口径

| ID | 验收 |
|----|------|
| S-01 | 登录卡「登录入口」下拉：平台管理 / 租户企业 |
| S-02 | 平台管理进入后首页为五步作业流，可点进 Studio / Hub / 租户 |
| S-03 | 租户企业无产业连接、资产复用、平台治理 |
| S-04 | 平台「进入」落到该租户工作台（可操作） |
| S-05 | 登录写入会话且 `setActorContext`；导航按角色裁剪 |
| S-06 | 无进销存/财务/行政模块与登录岗位 |

## 2. 需求资料（≥1）

| 类型 | 路径 |
|------|------|
| 文档对账 | `_web_pipeline/2026-08-18/pm/pm-1146-docs-alignment.md` |
| 功能树 | `_web_pipeline/2026-08-18/pm/pm-1143-saas-operator-pipeline-feature-tree.md` |
| Studio 规格 | `docs/文档/规格说明/Integration-Studio规格.md` |
| STU-001 | `docs/文档/验收/验收用例-STU-001-Studio配置主路径.md` |
| UI-FIRST | `.cursor/factoryos/UI-FIRST-CONFIG-PRINCIPLE.md` |
| PLATFORM-FIRST | `.cursor/factoryos/PLATFORM-FIRST-EXECUTION-STRATEGY.md` 阶段 1b |
| 白皮书 §7.5 | `docs/设计/Ax-OS-平台定位与战略白皮书-v1.0.md` 五域 IA |

## 3. 补充追问

是否还有补充？**无补充**（用户已确认文档对账后发「材料已齐」）

## 4. 用户确认

- [x] 材料已齐

## 5. stamp

```bash
./scripts/web_gate materials --materials _web_pipeline/2026-08-18/plan/materials-1143-saas-平台作业流.md
```

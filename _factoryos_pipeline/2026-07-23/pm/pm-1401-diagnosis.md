# PM 诊断单：双灯塔私有化 MVP（目标 2026-11）

- **日期**：2026-07-23
- **口令**：`【PM模式启动】`
- **对照**：白皮书 v1.1 · PRD v2.1 · `PM-GATES.md` · PLATFORM-FIRST · ADR-000～008 · 08 两次交付 · 04 实施手册 · 06 数据边界 · 10 云拓扑 · MVP/BASE/STU/UX 验收

## 0. 通读证据（绝对门禁）

| 分区 | 规模 | 执行 |
|------|------|------|
| `docs/` 全仓文件 | **233**（不含 `.DS_Store`） | 递归全量：md **108** · html **68** · json/yaml/csv/xlsx · png/svg **17** |
| `docs/准备/` | 21 md ≈6526 行 | 全篇通读（含 03/04/06/08/09/10/14/16/17/18 + 06-25 演进四件套） |
| `docs/文档/` | 架构/规格/验收/商业/连接器/接口/数据结构/业务图谱 | 全篇通读（含 ADR·五套验收·OpenAPI·Schema·samples） |
| `docs/设计/` | PRD/白皮书/墨刀/figma/modao + HTML | 全篇通读；`factoryos-v8.html` · `figma/capture-src` · modao 页面级核对 |
| 图片像素核对 | 17 张 png/svg | 登录 V4 · 旧 dashboard（废止 IA）· Figma Prove 废止六步 · 五张架构图 |

**磁盘现状备注**：`factoryos-v2/` 与 `factoryos-v2-bak1/` 当前工作树已删除（git 未提交删除）；线框真源以 `factoryos-v8.html/` + `figma/capture-src/` + PRD/白皮书为准。

## 1. 本轮目标（一句话）

为 **2026-11 前两家内部灯塔企业私有化上线**，在现有 Ax OS / FactoryOS 设计与 PLATFORM-FIRST 约束下，裁定 **最小且可优雅交付的 MVP 能力边界**（OA↔ERP 链路 + 车间→财务→行政全链路可追）。

## 2. 范围裁定

| 项 | 结论 |
|----|------|
| 是否落入 D1 通病五项 | **是** · 首期只承诺五项机制 + **报工**垂直场景（08 §3.2 · R1） |
| 垂直场景 | **报工**（QUERY_WO → 确认 → WORK_REPORT → 对账/Revert） |
| Path（A/B/C） | **初探更正（2026-07-23）**：两厂钉钉；**一家金蝶 → Path A**；**一家疑似无 ERP → Path C（B-Lite）**。详见 `pm-1417-path-fork-survey.md`。禁止硬拗双 Path A |
| 当前执行阶段 | PLATFORM-FIRST：**1b STU-UI 未结** → 须先平台联调 → 终端 UX → 再项目验证；不得跳阶段宣称 D1 |
| 是否抢跑禁区 | **有时间张力**：11 月双结案偏紧；须压缩并行窗口，但 **不得** 跳过 Shadow≥14d / 四 Gate / Studio 主路径 |
| 「OA」在 MVP 中的定义 | **钉钉 = OA/IM 入口与待办确认**（`conn-dingtalk`）；**泛微/致远传统 OA 读写 = 预留，不进 11 月硬范围**（连接器 `办公自动化/预留`） |
| 「财务轻松」 | **对账中心 + 审计导出 + Evidence + drift 告警**；**禁止**自动财务记账/付款/成本结转 |
| 「行政轻松」 | Studio 六步 + 人审三门 + 租户/权限 + Package 运维；非独立行政 OA 替换 |
| 私有化形态 | **Silo（每厂独立栈）** 优先（04 复制期建议 · ADR-007）；同制品、同 Registry 模型；私网 ERP 须 **Edge Agent** |

## 3. 缺口分级

| 级 | 缺口 | 建议 |
|----|------|------|
| A 阻断 | `conn-dingtalk` **仅 SKU 名，连接器仓无目录/samples** | 11 月前必须落 Pack + Blueprint + 验收样例 |
| A 阻断 | 阶段 **1b STU-UI** 未绿（PLATFORM-FIRST 当前） | 未绿禁止宣称「可配置私有化交付」 |
| A 阻断 | 私网 ERP 无 **Edge Agent** 出站方案则 D1 阻塞（17/Edge 规格） | 两厂摸底后立即排 Edge PoC |
| A 阻断 | 人审三门部分线框仍写 SHADOW→WRITE→FREEZE | 一律 **G-FREEZE → G-SHADOW → G-WRITE-APPROVE** |
| B 本轮应做 | 私有化 **安装包 + Runbook**（拓扑映射 10、运维规格） | 优雅私有化 ≠ 仅能跑通 Demo |
| B 本轮应做 | 灯塔 A 考古 Playbook + Package export → 灯塔 B import | 否则第二家回退为第二次「考古」 |
| B 本轮应做 | H-04 成功页：禁过早「已写账本」叙事（v8 `h5_worker_success` 冲突） | 以 capture-src / PRD 为准 |
| C 可延期 | 传统 OA 读写 · WMS/QMS/PLM · 计件工资 · Data-L3 数仓 · MCP 对外 · B-Lite 主推 · Experience Graph | 进 D2 / Y2 |

## 4. 文档冲突检查

| 冲突点 | 采用裁定（见 PM-GATES / PLATFORM-FIRST） |
|--------|------------------------------------------|
| 人审三门顺序 | **G-FREEZE → G-SHADOW → G-WRITE-APPROVE**（墨刀 v1.1 / 部分 capture-src gate 作废） |
| 登录 / IA | **登录 V4**；侧栏 **五域**；`ax-os-home-dashboard.png` 旧「工作台/集成工作室」**废止** |
| Studio 六步名 | **Connect→Discover→Map→Prove→Freeze→Export**；Figma Prove 图 Simulate/Publish/Monitor **废止** |
| 部署：云同栈 vs 厂内私有化 | **两灯塔私有化 = Silo 各一套**（数据不出厂）；拓扑对齐 10（App/RDS/Redis 分离）；禁止 App+PG 同机回退 |
| 「OA+ERP 打通」字面 | **钉钉入口 + ERP 账本** = 文档定版 Path A；≠ 泛微审批流替换 |
| 「车间→财务→行政」 | 车间写报工；财务看对账/审计；行政管配置与开写；**不是**一系统吃掉三系统 |
| 一年冲刺旧「三线并行」 | **废止**；以 14 v1.2 + PLATFORM-FIRST 为准，项目验证在阶段 3 |
| 双灯塔 vs 单哈森 | 08 §5 已定义 **灯塔 A + 灯塔 B**；A 全流程，B 验证复制 |

## 5. 建议下一步

- [x] 出功能树（feature-tree）→ `pm-1401-feature-tree.md`
- [x] 出 AC 草案 → `pm-1401-ac-draft.md`
- [ ] 用户审阅后：确认两厂 ERP/IM/是否私网 → 可开 `【Dev模式启动】`（材料准入）
- [ ] 需要改画布时再说「可以改 Figma」（本轮默认只读）

## 6. 一句话裁决（给决策者）

> **2026-11 优雅私有化双灯塔 MVP = 两套 Silo 私有化部署 × Path A（金蝶类 ERP 读写下账 + 钉钉 H5）× D1 五项 + 报工闭环 × Studio 配置主路径 × Shadow≥14d × Package 复制；财务侧交付「敢对账、能追责、能撤回」，行政侧交付「能配置、能审批开写」，车间侧交付「30 秒报工」——不做传统 OA 替换、不做自动财务、不做全量数仓。**

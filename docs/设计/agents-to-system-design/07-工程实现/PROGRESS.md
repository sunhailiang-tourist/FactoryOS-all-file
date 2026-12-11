# 工程落地进度（对照 SLICE-GWT-MATRIX）

| 切片 | DoD | 状态 |
|------|-----|------|
| S0–S8 | 矩阵全部 | **已落地** |
| P0 | 阶段自然推进 · CI · 现场黄金 integration | **已落地** |
| P1 | Playwright · SchemaCrawler CLI 常绿 · 覆盖率≥80% | **已落地** |
| 产品 V1 | 项目双验通 · 地图 HITL · 按叶开拆+观测窗 | **已落地（壳）** |
| 全量目录 | 金蝶 `T_META_CONSOLE*` 只读抓取真实功能树 | **已落地**（对账=表行数） |
| 待命目录可靠 | standby 门禁 · 汇总 · 对账/探针 · 禁假绿 | **已落地**（见架构落地-优化步骤） |
| 独立 SOP 预核 | 结构预核定 sop_ready · 模块钻取 · REA 主粮可达 | **已落地**（见独立SOP预核文档 Q0–Q5） |
| 功能详情向导 | 目标条·还差什么·单列必填·主CTA·证据折叠 | **已落地**（见功能详情向导化文档） |
| 功能预核档案卡 | L1 写 profile · 分类/blurb/human_gate · 详情按卡确认 · 列表 blurb | **已落地**（无 LLM · 确定性填空） |
| 预核业务流 | 全量 ops 构图 · 确定性核查 · 档案卡「+」/核查 · verified 注入待命+R1 | **已落地**（非 LLM · 见业务流呈现与核查文档 F0–F6） |
| 真逆向 | 点选待命叶 → REA∥SC∥SQL 证据 Job | **R0–R5 真 live 已接**（Job=`needs_human` 禁假绿；终态=`项目组/{系统}/模块/功能/Rn`；`live_verify.mode` 区分合同/真 live） |
| 真逆向增强方案 | R0–R5 指南 | **R0–R5 真 live 已落地** → [`../02-技术架构/架构落地-优化步骤-真逆向R5真Live-ExecuteBillQuery.md`](../02-技术架构/架构落地-优化步骤-真逆向R5真Live-ExecuteBillQuery.md) |

设计真源：[`产品设计-V1-项目地图HITL.md`](./产品设计-V1-项目地图HITL.md)（主路径：全量目录→点选→真逆向）  
真逆向增强：[`../02-技术架构/架构落地-优化步骤-真逆向Job增强.md`](../02-技术架构/架构落地-优化步骤-真逆向Job增强.md) · 终局模具：[`../00-开工入口/终局路径-逆向可隆到AI可调用.md`](../00-开工入口/终局路径-逆向可隆到AI可调用.md)

**深度复测**：[`REGRESSION-REPORT.md`](./REGRESSION-REPORT.md)  
→ 以 `scripts/ci.sh` 为准

## 产品 V1 怎么用

1. 打开 Web → **新建项目**：双验通绿  
2. **功能地图** → 抓取全量目录 → **L1 结构预核** → 看「模块数 / 独立 SOP」→ 点模块进功能 → **读档案卡**再确认闭环  
3. 可选 **L3 REA有界可达** → 档案卡确认 → **升待命** → **逆向**（R0–R5 写入 `项目组/{系统}/模块/功能/Rn`；全程 `needs_human`，禁假绿）
## 启动

```bash
# 一键门禁
bash docs/设计/agents-to-system-design/07-工程实现/scripts/ci.sh

# API :8787
cd 07-工程实现/后端-api && source .venv/bin/activate
PYTHONPATH=. uvicorn app.main:app --port 8787

# Web :5177
cd 07-工程实现/前端-web && npm run dev
```

身份头：`X-Actor-Id: actor_it|actor_biz|actor_audit|actor_admin`

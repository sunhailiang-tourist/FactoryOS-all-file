# plan-1716-mvp-管理端智能城市演示

- **类型**：新功能
- **材料准入**：`materials-1649-mvp-闭环演示前端.md`（已 `web_gate materials`）

## 元信息

| 项 | 值 |
|----|-----|
| 日期 | 2026-08-13 |
| 目标 | SaaS **管理端** MVP：优雅接入（钉钉+金蝶 / 可至约 5 系统）→ 卡点/通知/外呼/警告 → 资产沉淀复用；全节点模拟 AI；分职能可用按钮/聊天/多模态。**不做 H5** |
| module-id | `city-home` · `platform-tenants` · `ops-pulse` · `asset-hub` · `workbench` ·（复用增强）`studio-*` |
| AC | WEB-PROFILE **W-00～W-10** + 材料 **M-01～M-09** |
| 边界 | **无越权**（仅 `src/apps/web-admin/`） |
| 结构 | **无变更**（不增删 12 sector；Mock 落在已有 `mocks/`；新模块 `pnpm create:module`） |

## 2. 需求与 AC 对账

| AC ID | 验收标准 | Step |
|-------|----------|------|
| M-01 | 平台管理 / 租户管理 / 租户用户（分职能）入口可区分 | 2 |
| M-02 | 主故事：接入→打通→卡点协同→资产→复用 | 4～6 |
| M-03 | 各演示职能 ≥1 条业务链可用按钮跑通 | 7 |
| M-04 | 同职能可用聊天发起 → 确认卡 | 7 |
| M-05 | 同职能可见多模态入口模拟 | 7 |
| M-06 | 接入每步降智引导 + AI 建议 | 4 |
| M-07 | 主路径全节点模拟 AI | 1·4·5·6·7 |
| M-08 | Mock **仅**来自 `src/mocks/mvp-city/` | 1 |
| M-09 | 无 H5 独立交付 | 全 Step |
| W-00 | `./scripts/activate.sh` 可绿（本功能合入后） | 8 |
| W-02/W-04 | Query + MSW/RTL 冒烟 | 1·8 |
| W-06 | Playwright 壳层冒烟覆盖新城主路由 | 8 |

## 3. 红线对账（WEB-REDLINES）

| 红线 | 本需求 |
|------|--------|
| R-WEB-01 独立验收盘 | 仅 `activate.sh` / web_gate |
| R-WEB-02 无越权 | 不写 server / h5-worker / FactoryOS 契约 |
| R-WEB-03 结构 | 不改 12 sector / lock |
| R-WEB-04 层界 | pages 走 query；不直引 functions/RQ |
| R-WEB-05 注册制 | 新模块一律 `create:module` |
| R-WEB-07 契约 | Mock 演示可不新增 OpenAPI path；handlers 对齐自建 functions 或本地 fixture API |
| R-WEB-09 Test | Test 不改业务实现 |

## 4. Step 总览（必填）

| Step | 名称 | 解决什么问题 | 路径/模块 | 验收盘 |
|------|------|--------------|-----------|--------|
| 1 | Mock 城市数据 + AI 壳 | 假数据集中；全局 AI 旁白组件可挂 | `src/mocks/mvp-city/**` · `src/components/ai-coach/**` · session/role store | boundary · harness · vitest mocks/ai |
| 2 | SaaS 壳与城市场景首页 | 平台/租户/职能入口分清；城市感首页 | `layout/modules/{platform,city}` · `pages/city-home` · `pages/platform-tenants` | vitest · stories |
| 3 | 平台管租户 | 超管看租户列表/状态/进入租户 | `pages/platform-tenants` | RTL |
| 4 | 接入向导智能化 | 钉钉+金蝶主故事；五系统扩展；每步降智+AI | 增强 `studio-*` + mvp-city 数据 | RTL · Storybook |
| 5 | 运营脉搏 | 卡点/通知/外呼/警告可点处理 | `pages/ops-pulse` | RTL |
| 6 | 资产中枢 | 沉淀包列表 + Import 复用演示 | `pages/asset-hub` | RTL |
| 7 | 职能工作台 | 按钮链 + 聊天 + 多模态 跑业务 | `pages/workbench` | RTL |
| 8 | 联通打磨与验收盘 | 默认进城市首页；e2e；activate 绿 | router · e2e · activate | `pnpm check` · e2e · activate |

## 5. 数据流（Mermaid）

```mermaid
flowchart TB
  subgraph mock [mocks/mvp-city 唯一真源]
    tenants[tenants]
    systems[systems 钉钉金蝶…]
    flows[businessChains]
    ops[blockers notify outbound alerts]
    packs[assetPacks]
    ai[aiScripts]
  end
  roleSwitcher[角色/端切换] --> rbac
  rbac --> router
  router --> pages
  pages --> query
  query --> functions
  functions --> request
  request --> mswHandlers
  mswHandlers --> mock
  aiCoach[AiCoach 全节点] --> pages
  ai --> aiCoach
```

## 6. Step 列表

### Step 1 — Mock 城市数据 + AI 壳

- **路径**：`src/mocks/mvp-city/`（`index.ts` · `tenants.ts` · `systems.ts` · `chains.ts` · `ops.ts` · `assets.ts` · `ai-scripts.ts` · `roles.ts`）；`src/mocks/handlers/mvp-city.ts` 只读该目录；`src/components/ai-coach/`；`src/store/modules/mvp-session/`
- **AC**：M-07 · M-08 · W-02/W-04
- **功能**：集中假数据；角色上下文（platform_admin / tenant_admin / integrator / business_owner / supervisor）；AiCoach 浮层（旁白、建议、一键采纳）
- **验收盘**：`pnpm vitest run src/mocks src/components/ai-coach` · boundary · harness
- **风险**：handlers 禁止再内联业务假数据

### Step 2 — SaaS 壳与城市首页

- **路径**：`layout/modules/platform` · `layout/modules/city`；`pages/city-home`（`create:module`）
- **AC**：M-01 · M-08
- **功能**：端切换（平台管理 / 当前租户）；城市首页四象限：接入健康、运行脉搏、资产、AI 今日建议；顶栏角色切换
- **验收盘**：vitest mount city-home · Storybook
- **风险**：与现有 studio layout 并存；默认路由 Step 8 再切

### Step 3 — 平台管租户

- **路径**：`pages/platform-tenants`
- **AC**：M-01
- **功能**：租户卡片（系统数 2～5、影子/开写状态）；「进入租户」切到 city 壳
- **验收盘**：RTL
- **风险**：无

### Step 4 — 接入向导智能化（钉钉+金蝶 / 五系统）

- **路径**：增强现有 `pages/studio-*`；数据与文案来自 `mvp-city`；每步嵌入 AiCoach
- **AC**：M-02 · M-06 · M-07
- **功能**：Connect 选钉钉+金蝶（一键示例）/「五系统客户」模板；Discover/Map/Prove/Freeze/Export 每步「你现在该做什么」白话条；AI 建议映射与证明解读（Mock）
- **验收盘**：studio 相关 vitest/stories 更新
- **风险**：不改 Studio 六步名序；只加引导层与数据

### Step 5 — 运营脉搏（卡点/通知/外呼/警告）

- **路径**：`pages/ops-pulse`（`create:module`）
- **AC**：M-02 · M-07
- **功能**：四 Tab 或四卡：卡点、通知、外呼任务、警告；处理按钮更新 Mock 状态；AI 建议「先打给谁」
- **验收盘**：RTL
- **风险**：外呼仅为任务卡片，无真网关

### Step 6 — 资产中枢（沉淀/管理/复用）

- **路径**：`pages/asset-hub`
- **AC**：M-02 · M-07
- **功能**：资产包列表；查看内容摘要；「复用到新租户」向导（Mock Import 三步：选包→差量确认→完成）
- **验收盘**：RTL
- **风险**：不实现真 Package JSON 导出文件下载亦可；演示态完成即可

### Step 7 — 职能工作台（按钮 / 聊天 / 多模态）

- **路径**：`pages/workbench`
- **AC**：M-03 · M-04 · M-05 · M-07
- **功能**：按当前职能展示主业务链；三种模式切换：向导按钮、聊天（出确认卡）、多模态（语音/扫码/拍照入口模拟）；确认后写 Mock 执行记录
- **验收盘**：RTL 覆盖三模式至少各 1 case
- **风险**：聊天为规则/脚本回复，非真 LLM

### Step 8 — 联通打磨与验收盘

- **路径**：`router/browser-router.tsx` 默认进 `/city`；e2e 增主路径；AiCoach 挂齐关键页
- **AC**：M-01～M-09 · W-00 · W-06
- **功能**：故事线可连点；`pnpm check` · e2e · `activate.sh`
- **验收盘**：activate 全绿
- **风险**：包体 size-limit；注意懒加载

## 8. UI / 原型字段对账

- **命中判定**：**是**（对齐 PRD/线框语义 + 本轮智能城市演示；主路径字段表已列全，禁止空壳占位）

### 8.1 城市首页 `city-home`

| 区域 | 字段/元素 | 必有 |
|------|-----------|------|
| 顶栏 | 端切换 · 当前租户 · 角色 · AI 入口 | 是 |
| 接入健康 | 已连系统数 · 钉钉/金蝶状态灯 | 是 |
| 运行脉搏 | 开放卡点数 · 警告数 · 待外呼 | 是 |
| 资产 | 已沉淀包数 · 最近复用 | 是 |
| AI 今日 | 1 条主建议 + 采纳按钮 | 是 |

### 8.2 平台租户 `platform-tenants`

| 字段 | 必有 |
|------|------|
| 租户名 · 系统数 · 路径标签（Overlay） · 影子/开写 · 进入 | 是 |

### 8.3 Studio 引导条（各步）

| 字段 | 必有 |
|------|------|
| 本步标题（白话） · 你该做什么 · AI 建议 · 主 CTA | 是 |

### 8.4 运营脉搏 `ops-pulse`

| 类型 | 字段 | 必有 |
|------|------|------|
| 卡点 | 节点名 · 阻塞原因 · 负责角色 · 处理 | 是 |
| 通知 | 渠道(IM) · 摘要 · 已读/处理 | 是 |
| 外呼 | 对象 · 事由 · 状态(待呼/已呼) · 记录 | 是 |
| 警告 | 级别 · 来源(对账/接入) · 处置 | 是 |

### 8.5 资产 `asset-hub`

| 字段 | 必有 |
|------|------|
| 包名 · 版本 · 含系统 · 来源租户 · 复用 CTA | 是 |

### 8.6 工作台 `workbench`

| 模式 | 元素 | 必有 |
|------|------|------|
| 按钮 | 步骤条 · 主按钮 · 确认结果 | 是 |
| 聊天 | 输入 · 气泡 · 确认卡 · 执行 | 是 |
| 多模态 | 语音/扫码/拍照 入口 · 识别结果 Mock · 确认 | 是 |

## 确认项

- [x] 无 FactoryOS 越权写
- [x] 无未授权结构变更
- [x] Test failing tests 已规划（各 Step 先红后绿，`web_gate test`）
- [x] 已 `材料已齐` + `./scripts/web_gate materials`

## 用户确认

请审阅本 plan。同意后发送：**`确认规划`**  
（随后执行 `./scripts/web_gate plan --plan …` → Test 规划 → 再 `可以开始` 开 Step 1）

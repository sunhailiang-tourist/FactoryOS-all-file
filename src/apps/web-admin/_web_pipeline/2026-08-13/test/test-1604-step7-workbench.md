# test-1604-step7-workbench

- **对照 plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md`
- **Step**：7 — 职能工作台（按钮 / 聊天 / 多模态）
- **模式**：WebTest · failing first
- **命名**：`test-1604-step7-workbench.md`

## 1. 改动文件（仅测试）

| 路径 | 变更 | 职责 |
|------|------|------|
| `_web_pipeline/.../test/test-1604-step7-workbench.md` | 本文件 | Test 计划 |
| `e2e/step7-workbench-contracts.spec.ts` | 新增 · **先红（可跑）** | 模块/层界/脚本/链哨兵 |
| `test/pending-src/CityWorkbenchPage.test.tsx` | 新增 · 待复制 | §8.6 三模式各 ≥1 case |
| `test/pending-src/CityWorkbenchPage.stories.tsx` | 新增 · 待复制 | Storybook |
| `test/pending-src/mvp-city.step7.test.ts` | 新增 · 待复制 | 四职能业务链 + workbench 脚本 |

> **门禁说明**：无 Step 7 `code.ok`，Vitest/stories 先落 `pending-src/`。  
> 用户 `可以开始` → `./scripts/web_gate start --step 7` 后，**先**  
> `pnpm create:module --domain city --step workbench --label "职能工作台"`  
> 再把测试复制到：
>
> - `src/pages/city-workbench/CityWorkbenchPage.test.tsx`
> - `src/pages/city-workbench/CityWorkbenchPage.stories.tsx`
> - `src/mocks/mvp-city.step7.test.ts`
>
> `create:module` 会生成 `StudioWorkbenchPage.lazy.tsx`。Dev **必须改名为** `CityWorkbenchPage.lazy.tsx` 并同步 router lazy import。  
> **layoutId 已是 `city`**（`/city/workbench`）。禁止新建第三套壳。  
> **复用** `useMvpCityCatalog`。业务链必须进 `mocks/mvp-city/`（建议 `chains.ts` + catalog.chains），**禁止**页面内联链标题。  
> 占位 `/v1/city/workbench` 不当业务真源。聊天为规则/脚本回复，非真 LLM。  
> 执行记录用页面本地 state。不做默认路由（Step 8）。

## 2. AC 用例

| ID | 标题 | 类型 | 期望 |
|----|------|------|------|
| M-03 | 按钮跑通业务链 | RTL | 四职能各 ≥1 条链：步骤条 + 主按钮 → 确认结果 |
| M-04 | 聊天 → 确认卡 | RTL | 输入意图 → 气泡 → 确认卡 → 执行 |
| M-05 | 多模态入口 | RTL | 语音/扫码/拍照 均可见；点一种 → 识别结果 Mock → 确认 |
| M-07 | 模拟 AI | RTL | AiCoach `nodeId=workbench` |
| M-08 | 数据唯一真源 | RTL + e2e | 链标题来自 catalog.chains；页面不内联「灯塔鞋业」 |
| W-04 | 冒烟 | vitest / e2e | 先红后绿 |

## 3. 验收命令

```bash
cd src/apps/web-admin
pnpm exec playwright test e2e/step7-workbench-contracts.spec.ts   # 当前应红
# code.ok 并复制 pending-src 后：
pnpm vitest run src/pages/city-workbench src/mocks/mvp-city.step7.test.ts
```

## 4. 标准测试用例

| ID | 标题 | 期望（先红） |
|----|------|--------------|
| T7-00 | 四职能链 + AI | `listChainsForRole` 对 integrator / tenant_admin / business_owner / supervisor 各 ≥1；`nodeId: "workbench"` |
| T7-01 | 按钮模式 | tab「按钮」；步骤条含 chain.steps；点主按钮（chain.primaryAction）→「已执行」或执行记录 |
| T7-02 | 聊天模式 | tab「聊天」；输入链标题 → 发送 → 气泡 + 确认卡 → 执行 |
| T7-03 | 多模态 | tab「多模态」；语音/扫码/拍照 三个入口；点「语音」→ 识别结果 → 确认 |
| T7-04 | AiCoach | `data-node-id=workbench` +「采纳」 |

## 5. 与 plan 核对

| 项 | 结论 |
|----|------|
| 仅 Step 7 | ✅ 不改默认路由、不要求 activate 全绿（Step 8） |
| 不改业务实现（本回合） | ✅ 只写测试 |
| 无新 sector | ✅ `pages/city-workbench` 在已有 pages 内 |
| test.ok | 功能级已 stamp |

## 6. Dev 必须实现的公开 API（供转绿）

```ts
// mocks/mvp-city/chains.ts + catalog.chains
export type MvpBusinessChain = {
  id: string;
  roleId: MvpRoleId;
  title: string;
  steps: string[];       // ≥2，步骤条
  primaryAction: string; // 主按钮文案
};
export function listChainsForRole(roleId: MvpRoleId): MvpBusinessChain[]
// GET /v1/mvp-city/catalog 须带上 chains（handlers 只读目录，勿另写假数据）

// pages/city-workbench/CityWorkbenchPage.lazy.tsx
export default function CityWorkbenchPage()
// 只走 useMvpCityCatalog()；链按 useMvpSessionStore.role 切片
// tablist：按钮 · 聊天 · 多模态
// 按钮：role="list" 步骤条；主按钮 name=primaryAction；结果「已执行」
// 聊天：textbox · 发送 · 确认卡 · 执行
// 多模态：按钮 语音 / 扫码 / 拍照 · 识别结果 · 确认
// <AiCoach nodeId="workbench" ... />

// mocks/mvp-city/ai-scripts.ts 增补 nodeId: "workbench"

// router：name city.workbench · moduleId city-workbench · layoutId city · path workbench
// → /city/workbench
```

聊天回复必须来自当前职能的 chain（例如气泡含 `chain.title`），禁止页面写死「你好」。

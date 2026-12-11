# 架构落地 · 优化步骤 — 本地 REA 受控取证接入逆向

**状态**：已落地（A0–A5）。有 HAR 旧路径不变；无包走 REA/CDP 取证。  
**只改一件事**：点逆向时，若主粮没有本叶 FormId 的录包，用**已配置的本地 REA** + 项目创建时的 Web 地址/账号/密码，按本叶 FormId 自动跑受控场景取证；取证结果落入主粮后，继续走现有自动绑定与核对。界面增加「本地 REA」配置入口。

**落地约束（终审）**：有本 FormId 录包时路径零改动；核对 / `ensure_chain_pack` / 策略草稿规则不变。官方 scenario 无页内 `evaluate`，开单用 CDP `FormManager.ShowClientDynamicForm`（与试金石一致）；REA CLI 负责就绪检测与可选登录场景。

关联且本文件不改写的真源：

- [`架构落地-优化步骤-真逆向Job增强.md`](./架构落地-优化步骤-真逆向Job增强.md)
- [`架构落地-优化步骤-单链REA印证后写执行策略.md`](./架构落地-优化步骤-单链REA印证后写执行策略.md)
- [`架构说明书-现行-v1.2-最强逆向.md`](./架构说明书-现行-v1.2-最强逆向.md) §7
- REA 官方：`capture_browser_scenario` / `docs/browser-scenario-contract.md`（受控场景，非被动观察）

---

## 0. 需求对齐（已理解）

| 你要的 | 说明 |
|--------|------|
| 前置素材驱动 | 用项目已有的系统地址、账号、密码 + 本叶 FormId/动词，指定「拆哪一条」 |
| REA 自己取证 | 缺录包时调用本地 REA 的**受控场景**登录并打开该功能，抓网络素材 |
| 本地 REA 优先 | 界面可手动配置本地 REA；配置了就用配置；没配置且 PATH 也找不到 → 明确提醒必须配置 |
| 不替代核对 | 取证之后仍走现有：自动绑定 → 拆包 → 与对照核对 → 写执行策略 |

**不是**：全站盲爬；人在抽屉里手写 `chain.json`；只用被动观察却要求自动点菜单。

---

## 1. 现状（锁定）

| 位置 | 现在的行为 |
|------|------------|
| 新建项目 | 已收 `web_url` / `web_user` / `web_password`，写入 secret_ref |
| 逆向 R1 | `ensure_chain_pack` 按 FormId 在主粮找 HAR；没有就停，提示人去浏览器操作 |
| `adapters/rea` | 仅 `inspect-web-network-capture`（有 HAR 时）+ 本地解析；**未调用** `capture-browser-scenario` |
| 前端设置 | 有 Agents / 状态码 / SoD，**没有**本地 REA 配置页 |
| REA 解析 | `shutil.which("rea")`，不认用户指定路径 |

你本地已验证过的能力在 REA 第 2 套：**受控场景**（fill/click/wait）。平台没接这套，所以「你本地行、点逆向不行」。

---

## 2. 目标流程（改后）

```
点逆向（待命叶）
  → 已有本 FormId 录包？ → 是 → 自动绑定 + 核对 + 策略（现有）
  → 否 → 解析本地 REA（配置优先，否则 PATH）
       → 未配置且 PATH 无 → 抽屉停机：「请到 设置→本地 REA 配置」
       → 有 REA → 读项目 Web 密钥
       → 编受控场景：登录 → 按 FormId 打开本功能（优先 FormManager.ShowClientDynamicForm）
       → rea capture-browser-scenario → 网络落入 REA主粮/har/<verb>-<formId>.har
       → ensure_chain_pack → 核对 → 执行策略
```

一次只拆当前叶。不扫其它菜单。

---

## 3. 本地 REA 配置（界面）

### 3.1 菜单

| 项 | 值 |
|----|-----|
| 路由 | `/settings/rea` |
| 菜单文案 | `本地 REA` |
| 登记 | `前端-web/src/platform/registry.ts` 新增一项（与 Agents 同级） |
| 角色 | `admin`（与 Agents 一致；若需 IT 可用再扩） |

### 3.2 配置字段（落盘工作区，不进 git 密钥）

路径建议：`工作区-workspace/meta/rea_local.json`（或同目录加密约定与 secret 一致）。

| 字段 | 含义 |
|------|------|
| `rea_bin` | `rea` 可执行文件绝对路径；空则回退 `PATH` |
| `chrome_executable` | Chrome 系浏览器绝对路径（launch 模式） |
| `cdp_endpoint` | 可选，如 `http://127.0.0.1:9222`（connect 已开的调试 Chrome） |
| `scenario_enabled` | 是否允许受控取证（默认 true，需本机 REA 开关齐） |
| `prefer_connect` | true 时优先连已有 CDP，否则 launch |

### 3.3 解析顺序（绝对）

1. 读 `rea_local.json` 的 `rea_bin` 且文件存在 → 用它  
2. 否则 `PATH` 里的 `rea`  
3. 都没有 → **禁止**受控取证；抽屉明确：「未配置本地 REA，请打开 设置 → 本地 REA」  
4. 配置了但 `rea --version` / `doctor` 失败 → 同样停机并显示配置页入口，不静默改用假成功  

页面提供：**检测**按钮（跑 version/doctor 摘要）、**保存**、检测结果红/绿。

### 3.4 与 REA 官方环境变量

受控场景需本机已开（实施时写入检测说明，不替用户改系统全局除非检测提示）：

- `REA_BROWSER_SCENARIO_ENABLED=true`
- `REA_BROWSER_SCENARIO_EXECUTABLE_ROOTS_JSON`（含 chrome 所在根）
- `REA_BROWSER_SCENARIO_ALLOWED_ORIGINS_JSON`（含项目 `web_url` 的 origin）
- 密码用场景 secret 引用 / 环境变量名，**场景 JSON 不写明文密码**（与 REA 合同一致）；从项目 secret_ref 注入进程环境

检测页列出缺哪一项。

---

## 4. 受控取证怎么编（金蝶）

### 4.1 输入（全来自已有前置）

| 来源 | 字段 |
|------|------|
| 项目 secret | `web_url` `username` `password` |
| 本叶 | `form_id`、`verb`、节点名 |
| 本地 REA 配置 | bin、chrome、cdp |

### 4.2 场景骨架（第一版）

1. `start_url` = 项目 `web_url`  
2. 登录：fill 用户/密码 + click 登录（选择器进配置或金蝶默认表，可在配置页覆写 CSS）  
3. 打开功能：**优先**执行页内脚本 `FormManager.ShowClientDynamicForm('<FormId>')`（试金石已验证比点菜单稳）  
4. `wait_for` 表单区域可见  
5. 可选：点一次查询/刷新（配置默认动作；没有则只开单）  
6. capture 保留 network；落盘为 HAR 或把场景网络证据转成 `har/<verb>-<formId>.har`

第一版不做全菜单点击路径。菜单点击作二期可选。

### 4.3 失败怎么停

| 情况 | 行为 |
|------|------|
| 无 REA 配置 | 抽屉：必须配置；给「打开本地 REA 设置」 |
| 登录失败 / 开单超时 | `needs_human` + 原因码；不写假策略 |
| 取证成功但拆不出 FormId | 不绑错包；停并提示场景未真正打开本单 |
| 取证成功 | 写 HAR → 现有 `ensure_chain_pack` 自动生成清单/对照草稿 → 核对 |

---

## 5. 落点（文件级）

| 文件 | 改什么 |
|------|--------|
| `工作区-workspace/meta/rea_local.json` | 新建；本地 REA 配置真源 |
| `后端-api/adapters/rea/__init__.py` | `resolve_rea_bin()`；`capture_form_scenario(...)` 调 `capture-browser-scenario`；落 HAR |
| `后端-api/app/features/projects/reverse_jobs.py` | 无录包时先 `capture_form_scenario`，再 `ensure_chain_pack` |
| `后端-api/app/features/settings/`（或 projects 下） | `GET/PUT /api/v1/settings/rea` + `POST .../probe` |
| `前端-web` 设置页 `settings/rea` | 配置表单 + 检测 |
| `前端-web/src/platform/registry.ts` | 菜单「本地 REA」 |
| `ReverseJobDrawer.tsx` | 无 REA / 取证中 / 取证失败的文案与「去配置」入口；去掉「人手写 chain」话术 |
| 单测 | mock `capture-browser-scenario` 产出含 FormId 的 HAR；无配置时停机码固定 |

---

## 6. 明确不改

- 预核、升待命、流程图带入规则、`is_injectable`  
- 有录包时的自动绑定与字段核对逻辑（端点仍从对照读，不写死接口名）  
- 全站盲爬、活库写操作  
- 本版不实现 R5 执行代码 / Agent 注册  
- 不把 MCP 对话手势冒充平台进度；取证必须走 Job 内 CLI/适配器  

---

## 7. 成本与风险

| 项 | 判断 |
|----|------|
| 成本 | 中高。配置页+解析低；金蝶登录选择器与 FormManager 开单要实机磨一轮 |
| 风险 | 登录 DOM 随版本变 → 选择器可配置；FormManager 不可用时降级提示，不假绿 |
| 安全 | 密码不进场景 JSON 明文；配置文件权限与 secret 同级 |
| 对现有逆向 | 有 HAR 的叶子路径不变；只补「无 HAR」分支 |

---

## 8. 执行顺序（确认后按序）

| 序 | 交付 | 验收 |
|----|------|------|
| **A0** | 配置 API + `rea_local.json` + 设置页「本地 REA」+ 检测 | 无 bin → 红；有效路径 → 绿显示 version |
| **A1** | `resolve_rea_bin`：配置优先于 PATH | 单测覆盖三种：仅配置 / 仅 PATH / 都无 |
| **A2** | `capture_form_scenario`：登录+FormId 开单+落 HAR | 对一叶 FormId 主粮出现新 HAR 且含该 FormId |
| **A3** | `reverse_jobs` 无录包时调 A2 再绑定核对 | 抽屉显示「REA 取证中」；成功后有核对/策略或明确失败码 |
| **A4** | 抽屉文案与「去配置」链到 `/settings/rea` | 无配置时一键可到设置页 |
| **A5** | 回归：`test_landed_chain` / 自动绑定 / 新取证 mock | 全绿；有 HAR 叶子行为不回退 |

---

## 9. 验收（产品）

1. 未配置本地 REA、PATH 也无：点逆向 → 抽屉要求配置，不装死、不写假策略。  
2. 配置本机已验证的 `rea` + Chrome：对「主粮无此 FormId」的待命叶点逆向 → REA 自动登录并开单 → HAR 入库 → 自动绑定核对（本机无 REA 确认时仍可出策略草稿，规则与现网一致）。  
3. 主粮已有该 FormId 录包：不重复跑受控场景，直接绑定。  
4. 菜单「本地 REA」可改路径；改后优先用新路径。

---

## 10. 仍须人参与（本方案边界，确认后锁定）

| 人做 | 机器做 |
|------|--------|
| 安装本机 REA/Chrome，并在设置页填路径（一次） | 检测是否可用 |
| 新建项目时填系统地址与账号（已有） | 取证时读 secret 使用 |
| 金蝶登录框选择器若版本大变，在设置里改覆写 | 默认选择器 + FormManager 开单 |
| 确认写操作/落库另开（本版不做） | 只读取证与策略草稿 |

**不做**：要求人每条功能手导 HAR、手写 chain.json。

---

## 11. 确认用语

确认后实施：回复 **「确认本地 REA 受控取证方案，可以开始」**。  
确认前禁止写业务实现码（可继续讨论选择器与 connect/launch 默认）。

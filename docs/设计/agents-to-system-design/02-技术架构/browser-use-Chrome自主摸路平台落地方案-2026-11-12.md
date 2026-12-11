# browser-use × Chrome 自主摸路 · 平台落地方案

**版本**：落地-PLAT-BU-**v1.0.2** · 2026-11-12（兜底审核修订：LLM 端点 / 结果语义 / 轨迹组装 / CDP 独占）  
**实现状态**：**已落地**（`adapters/browser_use` + `POST /api/v1/browser-explore/jobs`；离线 AC 测试绿；真机 W2 须 CDP+LLM+`browser-use==1.0.2`）  
**性质**：可执行平台落地方案  
**口令**：`确认 browser-use Chrome 摸路方案，可以开始` / 用户「落地」  
**上游草案**：`browser-use-Chrome自主摸路-草案-2026-11-12.md`  
**工程挂载**：`07-工程实现/后端-api/adapters/browser_use/`  
**REA 中转**：同级专用目录 `adapters/browser_use/rea_transfer/`（见 §1.4；本版只锁目录与契约边界，**不实现** REA 消费）  
**钉死版本**：`browser-use==1.0.2`（PyPI/GitHub README 已核；升级另开里程碑）  
**求证基线**：官方 docs 1.0 + GitHub README/MIGRATING + Output 语义；业界分流备选不进主路径

**通用性**：合同与架构 **零** 目标业务系统专名、零专属单据/模块名；验收可用任意真实叶作样例，**不得**写进平台核心或单测硬编码路径。

---

## 0. 达标定义（唯一 DoD · 钉死）

对任意项目的任意业务叶，在 **BrowserExplore 模式** 且 **Chrome/CDP 就绪** 下跑完一轮自主摸路后，必须同时满足：

| # | 条件 | 不满足 = 未达标 |
|---|------|----------------|
| D1 | 平台发起的摸路 Job 有完整尝试记录（ok / failed+原因 / infra_unavailable），禁止静默成功 | 空跑当绿 |
| D2 | 至少完成：**附着会话 → 进/确认业务页 → 控件枚举 → ≥2 类操作尝试**（读/写均可；写类默认允许） | 只打开壳页 |
| D3 | 产出 **平台契约轨迹**（见 §4）：steps 可机读；含 locator / action / result / url_after | 只有自然语言聊天 |
| D4 | 能力 **平台通用**：核心零厂商 path；厂商差异仅在 Adapter/任务模板参数 | if 绑死某系统 |
| D5 | 功能 **独立可关**：关掉 BrowserExplore 不影响既有逆向/REA/清单链路 | 强耦合拆不开 |
| D6 | 失败诚实：infra/模型/定位/业务阻断必须点名错误码，禁止假完成 | 假绿 |

**手工验收画像（任意样例叶 · 路径不进合同）**：  
专用 Chrome 已登录 → 平台 Job 指向该叶 → Agent 自己找到页内主操作并实际点过至少两类（例如查看+新增，或编辑+查询）→ 叶盘出现合法 `explore_trace.json` → 报告无「静默 pending」。

---

## 1. 落地边界（清晰 · 锁死）

### 1.1 本方案负责（In）

| 能力 | 说明 |
|------|------|
| Chrome 受控附着 | 专用 profile + loopback CDP；或已调试前台 Chrome |
| 自主摸路 | 进页、枚举控件、规划并执行 **增删改查** 全链路尝试 |
| 会话编排 | `keep_alive` + 分阶段 task；预算可配 |
| 轨迹产物 | 平台 Schema 落盘 + workspace 原文 |
| 平台 Port | `BrowserExplorePort`：start / status / cancel / fetch_artifact |
| Adapter | `adapters/browser_use`：browser-use 真实现，禁止 Stub 充绿 |

### 1.2 本方案不负责（Out · 另轮）

| 排除项 | 原因 |
|--------|------|
| REA scenario / HAR / Evidence / 结案 | 另轮对接；本能力独立先绿 |
| Stagehand 路径固化、Skyvern 视觉主路径 | 互补备选，不进 v1.0 主路径 |
| Browser Use Cloud 浏览器 / 云计费默认 | 初期禁用 `Browser()` 默认云 |
| 业务语义定案（FormId 映射、权限模型） | 由上层清单/档案提供输入，本 Port 只消费 |
| 生产账套数据治理 | 策略允许写；环境由部署方自控（测试账套） |

### 1.3 依赖（最小）

- Python ≥3.11；钉死 **`browser-use==1.0.2`**（写入 lock / requirements）  
- 本机 Google Chrome / Chromium；CDP 可通（**探索 Job 独占该 CDP**，见 §5 M2）  
- **真实可调的 OpenAI 兼容 HTTP 端点**（`ChatOpenAI(model, api_key=..., base_url=...)`）  
  - **不是** Cursor 对话窗口本身；Cursor 若只提供 IDE Chat、无 HTTP API，则须另配 OpenAI/兼容网关/本地 Ollama  
  - 缺 key / 端点 → 开跑前失败：`llm_unavailable`（官方：配置错误在 browser 启动前抛出或 preflight error）  
- 叶/项目上下文：目标 origin、可选启动 URL/提示（**非**厂商硬编码）

### 1.4 REA 对接中转站（落地必建 · 本版只建仓）

**工程目录（口令后创建）**：

`07-工程实现/后端-api/adapters/browser_use/rea_transfer/`

| 约定 | 内容 |
|------|------|
| 职责 | browser-use 摸路产物 → REA 消费之间的 **唯一中转面**；契约、样例、导出/校验脚本将来落此 |
| 叶盘镜像 | `{leaf_artifact_root}/browser_use/v1/rea_transfer/`（由 TraceWriter 或导出器写入待对接包） |
| 本版做 | 目录 + `README.md`（边界说明）；可选空契约占位 `handoff.schema.json` 草稿 |
| 本版不做 | 不调用 REA CLI、不写 scenario、不改 `adapters/rea` 业务逻辑 |
| 独立 | REA 未接时，摸路主链路仍可单独绿；中转目录可空 |

**中转包最小意图（供下轮对接，本版不实现转换）**：`explore_trace.json` 引用 + 可选 controls/steps 投影；REA 侧只读此目录，禁止直抠 browser-use workspace 私有路径。

---

## 2. 平台定位与功能独立

```text
┌─────────────────────────────────────────────────────────┐
│ 平台 Job：browser_explore（独立 mode，可与其它 Job 并存）   │
└────────────────────────────┬────────────────────────────┘
                             ▼
┌─────────────────────────────────────────────────────────┐
│ BrowserExplorePort（平台 · 无厂商）                        │
│  start(leaf_ref, explore_spec) → job_id                   │
│  status / cancel / artifact                               │
└────────────────────────────┬────────────────────────────┘
                             ▼
┌─────────────────────────────────────────────────────────┐
│ adapters/browser_use（唯一真实现 v1）                       │
│  Chrome/CDP · ultrafast · js/cdp · schema 轨迹             │
└─────────────────────────────────────────────────────────┘
         │
         ├─► {leaf}/browser_use/v1/explore_trace.json (+ workspace/)
         └─► {leaf}/browser_use/v1/rea_transfer/   （中转位；可空）
```

**独立准则**：

1. **开关**：`ARW_BROWSER_EXPLORE_ENABLED`（或项目级 json）；默认建议 off 直至 P0 绿，正式开量再默认按产品定。  
2. **无反向依赖**：REA / Checklist / Drain **不** import browser-use 实现细节。  
3. **单责**：本 Port 只回答「浏览器里自主摸到了什么、做了什么」；不回答「binding 是否定案」。  
4. **轨迹两层**：Agent `output_model_schema` 只产出 **子集**（controls/steps）；**ExploreTrace 外壳**（job_id / error_code / phases / metrics）由 **TraceWriter 组装**，禁止指望模型一次吐出完整平台信封。

---

## 3. 最强技术策略（v1 锁死）

| 层 | 选择 | 求证依据 |
|----|------|----------|
| 浏览器 | 专用 Chrome + 独立 `user-data-dir` + `--remote-debugging-port`（loopback） | Chrome 136+ 禁默认 Profile 远程调试；官方 Browsers / README |
| 接入 | **主**：`Browser(cdp_url=..., keep_alive=True, allowed_domains=...)` | 官方；FAQ：`cdp_url` 模式域名守卫完整 |
| 备选 | `Browser('chrome')` | 官方；**注意**：附着前台 Chrome 时域名守卫弱于自启模式（FAQ 明文） |
| 禁用 | `Browser()` Cloud 默认 | README 默认即云；本地方案必须显式 local/cdp |
| 操作 | **显式** `mode='ultrafast'` + 不设 `use_vision=False` + REPL `js`/`cdp` | Ultrafast 仅对 bu-* 默认开启；自带 LLM **必须显式** mode |
| 模型 | `ChatOpenAI(..., base_url=可选)` 等；难任务 `reasoning='high'` | 官方 Models/Output；**禁止**默认 `llm=None`（会走 bu-fast 云网关要 BU key） |
| 编排 | 同一 Agent：`keep_alive` + `add_new_task` + 再次 `run()` | README / MIGRATING 明文 |
| 预算 | `run(max_steps=N, timeout=T)`；**有效浏览步 ≈ N−1**（末步为 delivery） | MIGRATING / Output |
| 写策略 | **允许**增删改查；靠测试环境约束 | 产品目标 |
| 域名 | `allowed_domains` 仅防外站；**不**开 `web_search`（与 allowed_domains 互斥） | README FAQ |
| 版本 | `browser-use==1.0.2` | PyPI + GitHub README 2026-11-12 |

**结果语义（编排必映射 · 官方 Output）**：

| `result.status` | 平台动作 |
|-----------------|----------|
| `completed` | 再看 `success`：`True`→可标完成；`False`/`None`→不得假绿，按轨迹/AC 判 `explore_agent_failed` 或部分完成 |
| `max_steps` / `timeout` | → `explore_budget_exhausted`；可读 `partial` |
| `error` | → `explore_agent_failed` 或细化；看 `result.error` |

`is_done()` ≠ 业务成功；`is_successful()` 仅为 Agent 自评。重要写操作须对照 `steps[].ok` / 页态，**禁止**只信 `success`。

**后期互补（不进本版实现）**：摸路稳定后 → Stagehand 固化复跑；DOM 敌对页 → Skyvern 兜底。

---

## 4. 平台契约（可验证）

### 4.1 ExploreSpec（输入 · 平台）

```json
{
  "leaf_ref": {"project_id": "...", "node_id": "..."},
  "target": {
    "allowed_domains": ["*.example.com"],
    "start_url": null,
    "hints": []
  },
  "policy": {
    "allow_mutations": true,
    "max_steps": 120,
    "timeout_sec": 2400,
    "phases": ["enter", "enumerate", "crud"]
  },
  "browser": {
    "cdp_url": "http://127.0.0.1:9222",
    "keep_alive": true
  },
  "llm": {
    "provider": "openai_compatible",
    "model": "required-non-null",
    "api_key_env": "OPENAI_API_KEY",
    "base_url": null,
    "reasoning": "high"
  }
}
```

`start_url` / `hints` 由上层注入；**核心校验只认结构，不认厂商字段名**。  
`llm.model` **必填**；`base_url` 空则走官方 OpenAI 默认；本地/网关必须显式填写。  
**禁止** `provider=cursor_chat` 之类无 HTTP 面的伪配置。

### 4.2 ExploreTrace（输出 · 平台）

路径约定（平台逻辑名）：`{leaf_artifact_root}/browser_use/v1/explore_trace.json`

```json
{
  "schema_version": "bu.explore.v1",
  "job_id": "...",
  "leaf_ref": {},
  "status": "completed | failed | infra_unavailable",
  "error_code": null,
  "browser": {"cdp_url": "...", "attached": true},
  "phases": [{"name": "enter", "ok": true}],
  "controls_found": [{"name": "...", "role": "button", "locator": {}}],
  "steps": [
    {
      "step_id": "s1",
      "phase": "crud",
      "action": "click|fill|navigate|js|other",
      "intent": "create|read|update|delete|navigate|enumerate|other",
      "locator": {"kind": "role|css|test_id|backend_node|other", "value": "..."},
      "ok": true,
      "url_after": "https://...",
      "note": ""
    }
  ],
  "workspace_ref": "relative/or/absolute",
  "metrics": {"steps_total": 0, "mutations": 0, "cost_usd": null}
}
```

### 4.3 错误码（诚实）

| code | 含义 |
|------|------|
| `infra_cdp_unavailable` | CDP 不通 / 无 target |
| `infra_browser_attach_failed` | 附着失败 |
| `llm_unavailable` | 模型端点/密钥失败 |
| `explore_budget_exhausted` | steps/timeout 耗尽 |
| `explore_page_unresolved` | 未能进入/确认业务页 |
| `explore_no_controls` | 枚举为空且未恢复 |
| `explore_agent_failed` | Agent 返回失败且无更细码 |
| `explore_cancelled` | 用户/系统取消 |

---

## 5. 功能模块（独立切片）

| 模块 | 职责 | 不负责 |
|------|------|--------|
| M1 InfraGate | 检查 CDP `/json/version`（及可选 target）；LLM 配置 preflight；失败 `infra_*` / `llm_unavailable` | 业务点击 |
| M2 SessionBroker | 创建 `Browser(cdp_url, keep_alive=True)`；**CDP 文件锁/租约**（探索 Job 独占）；`stop()` 回收；cancel → `agent.close()`（官方取消抬 `CancelledError`） | 任务文案 |
| M3 PhaseRunner | 单 Agent 多 phase：`add_new_task`→`run`；显式 `mode='ultrafast'`；映射 `status/success`→error_code；组装 Agent 子集 structured_output | 业务定案 |
| M4 TraceWriter | 合并外壳+子集，原子写 `explore_trace.json`；schema 校验 | 改业务库 |
| M4b TransferStaging | 投影到 `rea_transfer/`（可空包+README；不调 REA） | 调用 REA |
| M5 Port API | start/status/cancel/artifact | UI |

实现落点：全部在 `adapters/browser_use/` + 薄 Port 注册；**禁止**在平台内核写 browser-use 私有 API。  
**注意（官方）**：`cdp_url` / 附着 Chrome 模式下 `result.downloads` 常为空；下载勿当验收硬依赖。

---

## 6. 分阶段落地与验收（AC）

### 口令前

- 本文审阅通过；口令下达前 **禁止** 业务码。  
- Adapter 目录可保留 README/计划；实现须口令后。

### W1 · Infra + Hello（P0）

| AC | 验证 |
|----|------|
| AC-BU-01 | 独立 profile Chrome + CDP `json/version` 绿 |
| AC-BU-02 | Adapter 最小 run：显式 `ChatOpenAI` + `Browser(cdp_url)` + `mode='ultrafast'`；附着后读 title；TraceWriter 写出最小合法 ExploreTrace |
| AC-BU-03 | CDP 关掉 → `infra_cdp_unavailable`；缺 LLM 配置 → `llm_unavailable`；皆不假绿 |
| AC-BU-04 | lock 钉死 `browser-use==1.0.2`；代码路径无 `Browser()` 无参默认云 |
| AC-BU-04b | 存在 `adapters/browser_use/rea_transfer/README.md`；叶产物根下 `rea_transfer/` 可解析（可空包） |
| AC-BU-04c | 二次并发 start 同 CDP → 第二 Job 拒绝或排队（独占锁可测） |

### W2 · 单叶全链路摸路（P1）

| AC | 验证 |
|----|------|
| AC-BU-05 | phases `enter→enumerate→crud` 均有记录 |
| AC-BU-06 | `controls_found.length ≥ 1` 或诚实 `explore_no_controls` |
| AC-BU-07 | `steps` 中 `intent` 覆盖不少于 **2** 类（含至少 1 次 mutation **或** 显式记录「环境拒绝写」原因——默认应能写） |
| AC-BU-08 | trace 通过 schema 校验；且 `status=completed` 时若 `success is False` 不得标业务全成功 |

### W3 · Port 独立（P2）

| AC | 验证 |
|----|------|
| AC-BU-09 | `BrowserExplorePort.start` 可异步取 status/artifact |
| AC-BU-10 | 关闭功能开关后，既有测试/Job 全绿且无 browser_use import 泄漏 |
| AC-BU-11 | 平台单测零硬编码样例叶路径 |

---

## 7. 配置与开关

| 键 | 含义 | 默认建议 |
|----|------|----------|
| `ARW_BROWSER_EXPLORE_ENABLED` | 总开关 | 实现期 0；验收期 1 |
| `ARW_BROWSER_EXPLORE_CDP_URL` | CDP | `http://127.0.0.1:9222` |
| `ARW_BROWSER_EXPLORE_ALLOWED_DOMAINS` | 域名列表 | 项目注入 |
| `ARW_BROWSER_EXPLORE_MAX_STEPS` / `_TIMEOUT_SEC` | 预算 | 120 / 2400 |
| `ARW_BROWSER_EXPLORE_LLM_*` | model / api_key_env / base_url / reasoning | **必配 HTTP 兼容端点** |

项目级覆盖文件（逻辑名）：`meta/browser_explore/{project_id}.json`

---

## 8. 风险与对策

| 风险 | 对策 |
|------|------|
| browser-use 发版破 API | 钉 `==1.0.2`；升级单独里程碑 |
| iframe / 自定义控件 | ultrafast + js/cdp；允许诚实失败码 |
| 「Cursor 模型」无 API | W1 强制 LLM preflight；文档禁止伪接入 |
| `completed` 假绿 | 映射 `success` + steps；AC-BU-08 |
| LLM 费用与抖动 | 分阶段；可切换模型；记 `cost_usd` |
| 写操作污染数据 | 测试账套；产品不禁写 |
| CDP 与 REA/其它抢会话 | M2 独占锁；端口可配；探索与 REA 串行 |
| `max_steps` 语义 | 按 N−1 有效步编制预算 |

---

## 9. 明确不做（v1.0.2）

1. 不实现 REA 对接 / scenario 转化（**仅预留** `rea_transfer/` 中转站）  
2. 不实现 Stagehand / Skyvern 主路径  
3. 不默认 Cloud 浏览器 / 不默认 `llm=None`（bu-fast 网关）  
4. 不在平台核心写任何目标系统专名  
5. 不用 Stub Adapter 充验收绿  
6. 不把 Cursor IDE Chat 当成 LLM 驱动器

---

## 10. 兜底求证摘要（本轮）

| 主张 | 结论 | 来源 |
|------|------|------|
| 本机 CDP + keep_alive + add_new_task | **成立** | docs Browsers / README / MIGRATING |
| ultrafast + js/cdp 摸控件 | **成立**；非 bu 模型须显式 mode | docs Ultrafast / Tools |
| output_model_schema 结构化 | **成立**；仅子集，外壳自建 | docs Output |
| 钉 `1.0.2`、禁 `>=` | **成立** | PyPI + GitHub README |
| 禁 Cloud 默认 | **必要** | README 默认 Browser()=云 |
| 主路径可靠可落地 | **是**（附本版编排修正） | 综合 |
| 保证任意 ERP 100% CRUD | **不承诺**；靠 AC 诚实失败 | 官方能力边界 |

---

## 11. 收口

- **开工真源**：本文 **PLAT-BU-v1.0.2**  
- 口令：`确认 browser-use Chrome 摸路方案，可以开始`  
- 工程：`adapters/browser_use/` + **必建** `rea_transfer/`  
- 一键落地前检查清单：Chrome/CDP 绿 · LLM HTTP 配置齐 · 版本锁 1.0.2 · 开关策略明确  
- 初期计划 / 草案冲突时 **以本文为准**  

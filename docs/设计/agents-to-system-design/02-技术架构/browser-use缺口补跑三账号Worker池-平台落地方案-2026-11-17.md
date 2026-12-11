# browser-use 缺口补跑 · 三账号 Worker 池 · 平台落地方案

**版本**：落地-PLAT-BU-CFM-POOL-**v1.1.1** · 2026-11-17（**代码已落** WP0–WP3；WP4 真机待额度/运维前置）  
**相对 v1.1.0-draft（资深审核落地补齐）**：  
1. **H5 升格**：区分 RPM 限流 vs 周/月额度上限；Key 个数不足 + **额度探针/近期 429 熔断** 才可开池（防假绿）；  
2. **结案 stale**：新批创建即标记旧 `缺口清单结案.json` 为 `stale`；成功结案必须 `batch_id` 对齐；  
3. **入队语义钉死**：快照 = **点击瞬间可调度全集**（非「清单行数」）；修正历史「18 vs 13」误读；显式 truncated；  
4. **写类 gap 串行亲和**：同叶可变写能力默认单槽串行；`WRITE_OK` 仅放宽非冲突写测。  
**继承 v1.1.0**：叶盘写锁 · Attach=多 Chrome · 入队快照 · 结案完整性 · 配置迁移 · 性能 1.5～2.5× · mode 互斥防双领。  
**性质**：可执行平台方案（**先审后码** · 未收口令禁止改业务调度码）  
**口令（待发）**：`确认三账号Worker池方案，可以开始`  
**策略真源关联**：
- [`browser-use叶级假说能力图与缺口补跑-平台落地方案-2026-11-13.md`](./browser-use叶级假说能力图与缺口补跑-平台落地方案-2026-11-13.md)（PLAT-BU-CFM **v1.2.0**）
- browser-use 官方并行约束（GitHub）：一 Agent 一 Browser + **独立 profile 目录的浏览器进程**；禁止多进程共用同一 `user_data_dir`（Discussion #1794 · Issue #1832 · PR #3106）
- 审核画布：`cfm-pool-v11-audit`（对照 2026-11-16～17 全量 Job）

**现网数据锚点（验收叶可替换 · 专名不进常量）**（全量复算 2026-11-16～17 · 员工任岗 leaf）：

| 指标 | 实测 |
|------|------|
| Job | **23**（completed 16 / failed 6 / running 1）；失败率约 **26%** |
| 成功耗时 | min 15.9 · **p50 27.5** · avg 28.1 · max 51.1 **分钟** |
| CDP | **全部**单端口 `9222`；真重叠 >60s 的 Job 对 = **0**（串行锁成立） |
| 429/额度 | **23/23** worker 日志命中；典型为 **周/月使用上限**（code 1310），非单纯 RPM |
| Key 池 | 现盘主 Key + 2 BAK（共 3）仍全员 429 → **「Key 个数≥2」不足以证明可并行** |
| 清单 vs 批次（现盘） | 清单 **14** 行；批次 items **13**；差在 `list_schedulable` 跳过 `done/running/blocked` 与清单漂移，**不是** `GAP_BATCH_MAX` 截断 |
| 结案 | 磁盘上旧批 `batch-4505…` 的结案文件与当前 running `batch-64a5…` **batch_id 不一致**（跨批残留 / UI 易误读） |
| 覆盖率 | `coverage_real≈0.25`（verified 7/25） |
| 配置 | 多行 `JIEDIEUSERS` 经现网 dotenv 解析为 `'['`；**不可用** |

**性能承诺（验收用 · 非营销）**：  
- 理想上限 ≤ **K 倍**墙钟缩短（公式：≈⌈N/K⌉×单条 p50）；  
- **前置**：额度探针通过（§5.3 H5）；否则 **禁止**用 WP4 性能 AC 验收池模式；  
- 额度健康且失败可回队时，WP4 目标相对**同叶同 N 串行基线墙钟** **1.5～2.5×**；**不得**验收「满血 3×」；  
- 额度已穿时开池可能墙钟不降反升——属预期，须 STRICT 拒池而非调低倍率口号。

---

## 0. 一句话定案

> **默认保持现网单 CDP 串行一键补跑不变。**  
> 仅当显式打开池开关且 **开池硬门禁全部通过（含额度探针）** 时：  
> **可调度快照全量入队 + K 路隔离 Attach（账号↔已隔离 Chrome/CDP 1:1）+ 写类串行亲和 + 叶盘单写者汇聚 + 失败回队 + 结案 stale/完整性门禁**。  
> 目标：不丢任务、不降覆盖、不破坏主摸路/L1/REA；墙钟在额度健康时进入可验收加速区间。

---

## 1. 目标 / 非目标 / 绝对边界

### 1.1 目标（In）

| ID | 目标 |
|----|------|
| G1 | **点击一键瞬间**全部 **可调度**缺口入队快照（或显式 truncated）；结案前每条诚实终态；终态数=快照数 |
| G2 | 多账号时 **K 路并行补跑**（K=min(有效槽数, 池上限)；写类可降为串行亲和） |
| G3 | 与现网「一键补跑 / 结案 / 图谱补跑新增」语义兼容 |
| G4 | **主摸路 Job、单条 gap/run、L1、REA**；`GAP_POOL=0` 时摸路/L1 与改前等价（结案/写锁共用则更严不假绿） |
| G5 | 密钥不进叶盘产物、不进日志明文、不进 API 响应 |
| G6 | 并行下叶盘 JSON **无撕裂/丢失回写** |
| G7 | 开池不得在「额度已穿」时假绿通过 |

### 1.2 非目标（Out · 本版不做）

| ID | 非目标 |
|----|--------|
| O1 | 同 CDP / 同 Chrome profile 多线程抢页 |
| O2 | 为提速缩小缺口集合（只跑必达）或假 `verified_ok` |
| O3 | 自动拉起/托管云浏览器；本版仅本机 **预启动** 多 Chrome+CDP |
| O4 | 改 Q1–Q6 谓词或逆前主链路 |
| O5 | AI→真实层升格；跨叶调度 |
| O6 | 「一轮多验」波次加速（留后续小版） |
| O7 | 自动向 LLM 厂商充值/扩容额度 |

### 1.3 绝对边界（红线）

1. **池模式只作用于「缺口补跑批次」**；普通「启动真机摸路」仍走既有单 CDP。  
2. **CdpLease 按 `cdp_url` 隔离**：不同 CDP 可并行；**同一 CDP 仍禁止第二 Job**。  
3. **账号不得串台**：每个 Job 私有 env 注入 slot 凭据；禁止父进程轮换全局密码再起多子进程。  
4. **隔离=运维级多 Chrome**：每槽对应 **已用不同 `--user-data-dir` 启动** 的调试 Chrome + **不同** remote-debugging 端口；现网 `Browser(cdp_url=...)` **Attach 模式不负责再造 profile**。  
5. **不丢任务**：lease 超时回收；崩溃回队；结案门禁失败则 `needs_repair`，禁止冒充 completed。  
6. **开关默认关**：`ARW_BU_CFM_GAP_POOL=0` 与今日串行摸路等价。  
7. **`mode=pool` 时禁用串行 `continue_cfm_gap_batch_after_job` 领取下一条**（只允许 finalize + Pool 调度器领取），防双租。  
8. **叶盘 CFM 写路径互斥**（见 §6.4）；禁止 K 路无锁并发 `atomic_write` 同一批文件。  
9. **额度门禁不可跳过**：H5 失败时 STRICT 拒池（不得静默半并行）。  
10. **通用性**：正文零厂商 path 硬编码；账号/CDP 配置注入。

---

## 2. 问题陈述（为何要改）

现网一键补跑 = **1 缺口 ≈ 1 整轮摸路**，同 CDP 串行。  
全量复算：p50≈27.5 min、失败≈26%、**429/额度信号 100% 日志覆盖**，墙钟不可用。  

另已暴露串行层缺陷（池必须一并修，否则并行放大）：

- **入队语义易被误读**：清单行数 ≠ 可调度数（跳过 `done/running/blocked`；AI 项受 `GAP_INCLUDE_AI`）；历史「18 vs 13」不能当 MAX 截断证据；现盘约 **14 vs 13**。  
- **结案跨批残留**：旧批结案文件可与新批 `running` 并存且 `batch_id` 不一致，UI/人读易当成「本批已结案」。  
- 配置草稿 `JIEDIEUSERS` 多行数组 → dotenv 只得到 `'['`。  
- **Key 个数假绿**：3 Key 仍全员额度上限 → 开池前必须探针，不能只数 Key。

故：可开关多槽并行层 + **入队/结案/写盘/额度**加固，叠在 Gap 批次之上，不重写摸路内核。

---

## 3. 外部可靠依据（摘要）

| 来源 | 约束 | 本方案落点 |
|------|------|------------|
| browser-use PR #3106 / Parallel Browsers | 每 Agent 独立 Browser/进程级 profile | 每槽独立 Chrome 进程 + CDP |
| Discussion #1794 | 不能多进程共享同一 `user_data_dir` | 开池校验：dir/port 两两不同 |
| Issue #1832 | 共用 profile 示例已撤 | 配置失败拒绝开池 |
| 现网 `session_broker` | **仅** `Browser(cdp_url=...)` Attach | 隔离前置在运维拉起 Chrome，不在 Attach 参数里「假装」 |
| 现网 worker 日志 | 429 + 「每周/每月使用上限」 | H5 额度探针 / 熔断，不只数 Key |

---

## 4. 架构（清晰分层）

```text
工作台「一键补跑」POST .../cfm/gaps/run-batch
        │
        ▼
GapBatchOrchestrator
  · stale 旧结案（§6.5）
  · 冻结入队快照 enqueue_snapshot[] = 点击时可调度全集
  · 开池硬门禁（§5.3，含额度探针）
  · pool=0 → 既有串行路径（continue_after_job 可领下一条）
  · pool=1 → GapWorkerPool
        │
        ├─ Slot0: account0 + CDP0(已隔离 Chrome) + Job0
        ├─ Slot1: account1 + CDP1 + Job1   ⎫ 读类可并行
        └─ Slot2: account2 + CDP2 + Job2   ⎭ 写类默认亲和单槽（§7.5）
                │
                │  各 Job：phase_runner / Align 产出「候选回写」
                ▼
        LeafWriteGate（叶级互斥 · §6.4）
          · 合并 finalize / 缺口清单 / 对齐结果 / 批次 lease
                │
                ▼
        全终态？→ 结案完整性门禁（batch_id 对齐）→ 缺口清单结案.json
        否则 slot 继续领取 pending（仅 Pool 调度器）
```

**不改 `phase_runner` 摸路算法**；改调度、注入、写汇聚、额度门禁与结案语义。

---

## 5. 配置契约（安全 · 可解析 · 开池硬门禁）

### 5.1 推荐配置（单行 JSON）

```bash
ARW_BU_CFM_GAP_POOL=0
ARW_BU_CFM_GAP_POOL_MAX=3
ARW_BU_CFM_GAP_POOL_STRICT=1
ARW_BU_CFM_GAP_POOL_MIN_KEYS=2
# 额度探针：开池前对 Key 池做一次最小 chat；失败或命中「上限/quota」类文案 → 拒池
ARW_BU_CFM_GAP_POOL_QUOTA_PROBE=1
# 近期熔断：扫描叶相关 worker 日志，窗口内「使用上限/1310」命中率超阈 → 拒池
ARW_BU_CFM_GAP_POOL_QUOTA_LOOKBACK_JOBS=8
ARW_BU_CFM_GAP_POOL_QUOTA_FAIL_RATIO=0.5
# 写类串行亲和（默认开）：可变写 gap 只派同一 slot，避免三账号改同一业务单
ARW_BU_CFM_GAP_POOL_WRITE_AFFINITY=1
# 仅当已书面确认多账号写测隔离后，才允许关闭亲和（仍建议保持 1）
ARW_BU_CFM_GAP_POOL_WRITE_OK=0

# 单行 JSON；cdp_url / user_data_dir 必须两两不同
# user_data_dir = 该槽 Chrome 启动时使用的目录（审计用）；Attach 只使用 cdp_url
JINDIE_USERS_JSON=[{"username":"...","password":"...","cdp_url":"http://127.0.0.1:9222","user_data_dir":"/path/profile-a"},{"username":"...","password":"...","cdp_url":"http://127.0.0.1:9223","user_data_dir":"/path/profile-b"},{"username":"...","password":"...","cdp_url":"http://127.0.0.1:9224","user_data_dir":"/path/profile-c"}]

# 串行回退仍需要（pool=0 或硬门禁失败且 STRICT=0）
JINDIE_USERNAME=...
JINDIE_PASSWORD=...
```

### 5.2 兼容与迁移（阻断项）

| 项 | 约定 |
|----|------|
| `JINDIE_USERNAME` / `JINDIE_PASSWORD` / 默认单 CDP | **永久保留**；pool=0 真源 |
| `JIEDIEUSERS` 多行数组 | **禁止作为真源**；检测到仅能解析出残缺值 → 开池失败 |
| `JINDIE_USERS_JSON` 缺失或非数组 | 开池失败 |
| 缺 `cdp_url` 的元素 | 槽无效；**禁止**回落到大家抢 9222 |
| `user_data_dir` | 必填（审计+互异校验）；语义=Chrome 启动目录，不是 Attach 魔法参数 |

### 5.3 开池硬门禁（全部通过才 `mode=pool`）

任一门禁失败：

- `STRICT=1`（默认）→ API 明确错误，**不启批**（调用方改 `POOL=0` 重试串行）  
- `STRICT=0` → 记 note，**强制串行**（可预期，非静默半并行）

| # | 门禁 | 失败含义 |
|---|------|----------|
| H1 | `JINDIE_USERS_JSON` 合法且 ≥2 有效槽 | 配置不可用 |
| H2 | `cdp_url` 两两不同；`user_data_dir` realpath 两两不同 | 会串会话 |
| H3 | 每槽 CDP `/json/version` 可达 | Chrome 未按槽拉起 |
| H4 | K=min(有效槽, MAX)≥2 | 不够并行 |
| H5a | LLM Key 池去重后个数 ≥ `MIN_KEYS`（默认 2） | 并行无备用切换空间 |
| H5b | **额度探针**（`QUOTA_PROBE=1` 默认）：对池内 Key 各做一次最小请求；任主路径 Key 返回「使用上限 / quota / 1310」类 → **失败** | 防 Key 个数假绿（现网 3 Key 仍全员上限） |
| H5c | **近期熔断**：最近 `LOOKBACK_JOBS` 条本叶（或全局）worker 日志中，上限类命中率 ≥ `FAIL_RATIO` → **失败** | 探针偶发通过但额度已枯竭 |
| H6 | 单账号回退凭据在 STRICT 串行降级路径可用 | 避免「池挂了串行也挂」 |
| H7 | 账号互踢预检位：`ARW_BU_CFM_GAP_POOL_ACCOUNT_OK=1`（运维实测三号同登不互踢后置位） | 未确认则 STRICT 拒池 |
| H8 | 写亲和策略已配置（默认 `WRITE_AFFINITY=1`）；若 `WRITE_AFFINITY=0` 则必须 `WRITE_OK=1` | 防三路改同一单 |

**H5 判定口径（钉死）**：

| 信号 | 归类 | 开池 |
|------|------|------|
| 瞬时 RPM / retry-after 且换 Key 后成功 | 限流可消化 | 可通过（记 note） |
| 「每周/每月使用上限」/ code 1310 / 明确 quota exhausted | **额度已穿** | **拒绝** |
| 探针超时/网络错误 | 不确定 | STRICT 拒绝；STRICT=0 降串行 |

### 5.4 密钥安全

| 规则 | 说明 |
|------|------|
| 叶盘 | 批次/结案/对齐 **零** password |
| Job spec | 仅 `credentials_ref=slot:{i}`；密码只在 **该 Job worker 进程 env** |
| 日志 | 禁 print 密码；可打 `slot_id` + username；探针日志只记 Key 指纹（末 4 位） |
| .env | gitignore；文档示例占位符 |
| 账号权限 | 开池前确认测试号最小写权限；生产号禁止入池 |

---

## 6. 队列 · 快照 · 状态机 · 写汇聚（不丢任务）

### 6.1 入队快照（钉死语义）

**定义**：`enqueue_snapshot` = 点击「一键补跑」瞬间 `list_schedulable_gaps(leaf)` 的结果  
（跳过清单中 `done` / `running` / `blocked`；AI 项遵从 `GAP_INCLUDE_AI`）。

**不是**：缺口清单 JSON 的全部行数。清单行数 > 快照数 **可以合法**（例如某条仍 `running`、或已 `done` 未清）。

一键补跑时：

1. `candidates = list_schedulable_gaps` 的**未截断全集**（实现上：先算全量再切 MAX）  
2. `selected = candidates[:GAP_BATCH_MAX]`  
3. 若 `len(candidates) > GAP_BATCH_MAX`：批次头 `truncated=true` + `omitted_gap_ids[]` + API `message_zh` 明示；验收叶默认要求 `truncated=false`  
4. 写入 `batch.enqueue_snapshot`（= selected 的 gap_id 列表冻结）与 `items[]`  
5. **后续清单变动不自动扩缩本批**；新缺口下次一键再入队  
6. 批次头可记 `list_row_count` / `schedulable_count` 便于审计「清单 vs 可调度 vs 入队」

### 6.2 产物与字段

复用：

- `能力图/缺口补跑批次.json`  
- `能力图/缺口补跑/{gap_id}.json`  
- `能力图/缺口清单结案.json`  

扩展：

```text
batch.mode = "serial" | "pool"
batch.pool_k = K
batch.enqueue_snapshot = [gap_id...]
batch.list_row_count / schedulable_count
batch.truncated / omitted_gap_ids
batch.status ∈ running | completed | needs_repair
batch.write_affinity = true|false
item.lease = { slot_id, job_id, username_redacted, cdp_url, leased_at, heartbeat_at, attempt }
item.mutate_class = "read" | "write" | "unknown"   # 调度亲和用
item.state ∈ pending|leased|running|cleared|done|failed_retryable|skipped_no_block|blocked

verdict.batch_id          # 必须与当前完成批一致
verdict.stale = true|false
verdict.superseded_by     # 被哪次新批作废（若有）
```

### 6.3 状态迁移

```text
pending → leased（CAS）→ running（start 成功）
  → cleared | done | blocked
  → failed_retryable →（attempt < MAX）pending
  → skipped_no_block（不可重试；仍计终态）
```

租约 TTL 建议 `1.2 × timeout_sec`；无心跳 → 收回 pending 且 attempt+1。

### 6.4 叶盘写汇聚（修并行撕裂）**硬条款**

| 规则 | 要求 |
|------|------|
| 互斥域 | 同一 `leaf` 下：`对齐结果` / `缺口清单` / `缺口补跑批次` / `缺口补跑/*.json` / `缺口清单结案` |
| 实现 | **叶级 file lock**（如 `能力图/.write.lock`）或 **仅 Orchestrator 进程**串行应用各 Job 的「回写意图」 |
| Job 内 | Align 可在锁内完成；禁止 K 路无锁各写各的 |
| 失败 | 抢锁超时 → 该次回写进入重试队列；**不得**跳过 finalize 假装成功 |
| 串行 mode | 同锁亦可包一层（统一路径），避免两套写语义 |

### 6.5 结案完整性与 stale（修跨批残留）

#### 6.5.1 新批创建时（任何 mode）

1. 若已存在 `缺口清单结案.json`：写入/覆盖为带 `stale=true` 的标记（保留原 `batch_id` / `judged_at` 作审计），或另写旁路字段；**FE 不得把 stale 结案展示为当前批成功结案**。  
2. `superseded_by = 新 batch_id`。  
3. 禁止在「新批仍 running」时展示旧结案为有效。

#### 6.5.2 成功结案门禁

仅当同时满足才允许 `write_gap_list_verdict` 且 `batch.status=completed`：

1. `batch.status` 原为 `running`  
2. 每一 `enqueue_snapshot` 项均属终态集合  
3. `len(终态) == len(enqueue_snapshot)`  
4. 无 `leased/running/pending/failed_retryable`  
5. 写出的 `verdict.batch_id == batch.batch_id` 且 `stale=false`

否则：`batch.status=needs_repair`，**禁止**用「成功完成」语义覆盖；可留草稿字段。

API/FE：`needs_repair`、`verdict.stale` 必须可见。

### 6.6 调度互斥（修双领）

| mode | 谁领取下一条 pending |
|------|----------------------|
| `serial` | 现有 `continue_cfm_gap_batch_after_job` |
| `pool` | **仅** `GapWorkerPool.on_job_finished`；`continue_*` 对领取 **no-op**（仍可调用 finalize） |

---

## 7. Worker 池行为

### 7.1 启批

1. stale 旧结案（§6.5.1）  
2. 跑开池硬门禁（§5.3）  
3. 写批次快照（§6.1）  
4. 一次最多 start **K** 个 Job（受写亲和约束，见 §7.5）  
5. 单槽 start 失败 → 该 gap `failed_retryable`/`skipped_no_block`；他槽继续  

### 7.2 凭据与 CDP 注入

在 **该 Job 的 worker 子进程**内设置：

```text
JINDIE_USERNAME / JINDIE_PASSWORD / ARW_WEB_*  = slot.*
spec.browser.cdp_url = slot.cdp_url
```

**不**向 Attach 的 `Browser(...)` 伪造「改 user_data_dir 即隔离」。  
审计字段记录 `slot.user_data_dir` 与运维声明一致即可。

### 7.3 完成与续跑

Job 结束 →（锁内）finalize/Align 汇聚 → Pool 为该 slot 领下一条（写亲和规则）→ 全终态则结案门禁。

### 7.4 本版粒度

**1 gap : 1 Job : 1 slot**（与官方并行示例同构）。  
一轮多验 = 后续小版，不得替代本版队列完整性。

### 7.5 写类串行亲和（本版硬默认）

| 规则 | 要求 |
|------|------|
| 分类 | 缺口按能力标注 `mutate_class`：`write`（分配/撤销/保存/提交/审核等可变写）/ `read`（查询/查看类）/ `unknown`（按 write 处理） |
| 默认 `WRITE_AFFINITY=1` | 任意时刻 **至多 1 个** `write|unknown` Job 在跑；`read` 可占满剩余槽并行 |
| `WRITE_AFFINITY=0` | 仅当 `WRITE_OK=1` 且运维确认多账号写测数据隔离；否则 H8 拒池 |
| 目的 | 降 ERP 同单互踩；读多写少叶仍能吃到接近 K 倍读并行 |

---

## 8. 对现有功能的影响面

| 模块 | `POOL=0` | `POOL=1` |
|------|----------|----------|
| 主摸路 | 无变化 | 无变化 |
| 单条 gaps/{id}/run | 无变化 | 默认仍单 CDP（本版不强制进池） |
| 串行一键 | 等价 + **统一**写锁/结案 stale/完整性（更严不假绿） | 不走串行领取 |
| CdpLease | 不变 | 多 url 多锁 |
| L1 / REA | 不变 | 不变 |
| 运维 | 无 | **必须**预启 K 套 Chrome；额度健康；账号不互踢 |

说明：`POOL=0` 也会受益于 stale/完整性/写锁——有意的正确性加固；AC 覆盖「未全终态不得 completed」「stale 结案不可当成功」。

---

## 9. 代码落点（增量）

| 模块 | 职责 |
|------|------|
| `config.py` | `JINDIE_USERS_JSON`、门禁、Key 计数、额度探针/熔断参数、写亲和开关；保留单账号 |
| `cfm_gap_pool.py`（新） | Slot、硬门禁（含 H5b/c）、CAS、Pool 调度、写亲和、结案完整性 |
| `cfm_quota_gate.py`（新·建议） | 最小 chat 探针 + worker 日志熔断（无密钥明文） |
| `cfm_leaf_write.py`（新·建议） | 叶级写锁 + 汇聚 API |
| `cfm_gap_run.py` | 快照字段、stale 结案、lease、与锁集成；`list_schedulable` 全量+截断分离 |
| `service.py` | batch 分支；pool 时禁用串行领取 |
| `job_worker.py` / `port.py` | Job 私有 env + cdp |
| `phase_runner.py` | **尽量不改**；最多在 finalize 调用改走写锁 |
| FE | mode/k/repair/slot/`verdict.stale` 只读 |
| tests | 门禁/CAS/双领/结案/stale/锁/写亲和/额度假绿/POOL=0 回归 |

---

## 10. 运维前置（开池日）

1. 拉起 K 个 Chrome：`--remote-debugging-port` 与 JSON 一致；**各自** `--user-data-dir`  
2. 三账号同时登录 **不互踢** 实测通过 → 置 `ACCOUNT_OK=1`  
3. 写测：默认保持 `WRITE_AFFINITY=1`；仅隔离数据完备时才考虑 `WRITE_OK=1` 关亲和  
4. **额度健康**：探针通过；近期 worker 无大面积「使用上限」；必要时换套餐/等重置后再开池  
5. 仅此时置 `ARW_BU_CFM_GAP_POOL=1`  

---

## 11. WP 节奏

| WP | 内容 | 完成定义 |
|----|------|----------|
| WP0 | 配置+硬门禁+Key 计数+**额度探针/熔断**（默认关池） | 坏 JSON/`JIEDIEUSERS` 残缺/重复 cdp·dir/额度已穿 → 拒绝 |
| WP1 | 快照入队（全量+截断分离）+lease/CAS+**stale 结案**+写锁 | 单测：未全终态不得 completed；跨批 stale；崩溃回队 |
| WP2 | Pool 启 K Job + 禁用串行双领 + 私有 env + **写亲和** | POOL=0 回归绿；双 CDP smoke；写类同时 running≤1 |
| WP3 | FE：mode/k/needs_repair/slot/stale | 主摸路 UX 不变；stale 结案不显示为成功 |
| WP4 | 真机验收 | **先**额度探针绿；同叶同 N 串行基线墙钟已记；池模式倍率落在 **1.5～2.5×**；终态数=快照数；无密码泄漏 |
| WP5 | FD 增量 + 方案转正 | 口令后 |

---

## 12. 验收 AC

| ID | 断言 |
|----|------|
| AC-P01 | `GAP_POOL=0` 主路径摸路/L1 与改前一致；结案/写锁共用则「更严但不假绿」 |
| AC-P02 | `GAP_POOL=1`：同时 running≤K 且 cdp_url 互异 |
| AC-P03 | `enqueue_snapshot` = 点击时可调度全集（或显式 truncated）；终态数=快照数；可审计 list_row≠schedulable |
| AC-P04 | kill Worker → gap 回队可重试；不丢出账 |
| AC-P05 | Job/叶盘/API **无** password |
| AC-P06 | 重复 dir/cdp 或 JSON 残缺 → 拒绝开池（STRICT） |
| AC-P07 | 单 CDP 锁测例仍绿；主摸路不走 Pool |
| AC-P08 | Align 证据规则未放宽 |
| AC-P09 | 并行下两 Job 交错 finalize **不**产生坏 JSON / 丢 item |
| AC-P10 | `mode=pool` 时串行 continue **不**领取新 gap |
| AC-P11 | 未全终态时不得 `batch.status=completed` 成功结案 |
| AC-P12 | Key&lt;MIN_KEYS 时 STRICT 拒绝开池 |
| AC-P13 | 模拟「使用上限/1310」探针或熔断 → STRICT **拒绝**开池（假绿回归） |
| AC-P14 | 新批创建后旧 verdict 必 `stale=true`；FE/API 不以 stale 为当前成功结案 |
| AC-P15 | `WRITE_AFFINITY=1` 时 `write|unknown` 同时 running ≤ 1 |
| AC-P16 | WP4：额度绿前提下，相对同叶同 N 串行基线墙钟落在 **1.5～2.5×** |

---

## 13. 风险与对策

| 风险 | 等级 | 对策 |
|------|------|------|
| 额度已穿仍开池（数据：23/23） | **高** | H5a+H5b+H5c；WP4 额度前置；达不到则拒池 |
| 429 RPM 放大 | 高 | Key 池切换；回队；验收只认 1.5～2.5× |
| 金蝶互踢 | 高 | H7 `ACCOUNT_OK`；失败拒池 |
| 写盘竞态 | 高 | §6.4 写锁/单写者 |
| 写操作打架 | 高 | §7.5 写亲和默认开；`WRITE_OK` 仅显式放宽 |
| 跨批结案误读 | 高 | §6.5 stale + batch_id |
| 运维未起齐 Chrome | 高 | H3 可达性门禁 |
| 实现误改主摸路 | 高 | 默认关；AC-P01/P07 |

---

## 14. 决策摘要

| 问题 | 答案 |
|------|------|
| 能否按 v1.1.0 直接落码？ | **否**；须本 **v1.1.1-draft** |
| 不遗漏？ | 可调度快照全量入队 + 终态门禁 + 回队（≠清单行数） |
| 高性能？ | K 隔离 Chrome；**额度健康**时验收 1.5～2.5×；额度已穿拒池 |
| 不破坏现网？ | 默认关；池仅补跑；串行领取与池互斥 |
| 安全？ | 私有 env；禁泄密；多 Chrome 隔离；写亲和；stale 结案 |

---

## 15. 口令与落地状态

口令已收（「按照文档一次性落地」）→ **WP0–WP3 代码已落**（默认 `GAP_POOL=0`）。  

**开池日 checklist**：额度探针绿 · `ACCOUNT_OK=1` · 预启三 Chrome · 填写 `JINDIE_USERS_JSON` · 再置 `ARW_BU_CFM_GAP_POOL=1` → WP4 真机验收 1.5～2.5×。

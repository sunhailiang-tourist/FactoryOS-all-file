# 先验资料台 · WebAPI 双轨通用性落地方案

**日期**：2026-11-04（修订：同日评测补洞；同日按文档编码落地；同日平台/项目边界清厂商硬种子后文档对账）  
**状态**：**已落地**（P0–P4 已实现；回归见 §7）  
**范围真源**：`prior_library.fetch_url` · `prior_connect` · `connect_auth_fetch` · `webapi_catalog` · `prior_agent_search` · PriorDesk 预览  
**问题真源（开修前）**：换系统时「上传 .env 即抓」与「无 .env、Agent 联网公开候选即抓」应同属通用产品能力。  
**开修口令**：已执行；本刀范围内业务实现已合入。

**通用性现状（落地后代码核对 · 2026-11-04）**

| 能力 | 现状 | 说明 |
|------|------|------|
| 无 env + 公开候选 | **已达** | 公开轨；不报 `connect_env_missing` |
| 有 env + BASE 同 host | **已达** | 鉴权轨 + `LOGIN_BODY` / 默认 body 兼容 |
| 无 env + 公网需登录 | **已达（合同态）** | 走公开轨；薄页/失败提示上传连接配置（G3a） |
| 公开 OpenAPI JSON → Fox | **已达** | P2：两轨可解析 JSON 均可进 catalog |
| Agent 搜索无厂商硬表 | **已达** | P3：hub / official_probe 无产品站硬编码；枢纽只来自项目 `sources` / 通用检索 |
| 空 `sources.json` | **可用** | 走锁定 §7.1.1 默认四渠道；新建自动种 sources **延期**（不挡本刀） |

---

## 0. 目标与非目标

### 0.1 目标合同（必须同时成立）

| ID | 合同 | 验收句 | 时点 |
|----|------|--------|------|
| G1 | **有连接配置** | 上传满足「最小配置集」（§0.3）的 `connect.env` 后，对 `BASE_URL` 同 host「爬取数据」走鉴权轨；失败带可读 `detail`（含 `auth_failed` / `thin_content`） | 本刀 P1+ |
| G2 | **无连接配置 · 公开** | Agent inbox 的公开 URL 不依赖 `.env`，走公开轨；**不得**报 `connect_env_missing` | 现状已具备；P0 锁测 |
| G3 | **双轨互不抢** | `needs_connect_auth=false` 不因缺 env 报 `connect_env_missing`；`true` 且无 env → **仅** `connect_env_missing` | 现状已具备；P0 锁测 |
| G3a | **公网需登录无 env** | 公网 IP/域名在**无** connect.env 时：`needs_connect_auth=false`，走公开轨；若抓取失败/薄页，`detail` 须提示「若目标需登录请上传连接配置」（**不**伪造 `connect_env_missing`，避免把真公开站误判） | **本刀必做**（文案增强；判定逻辑保持「仅私网或 BASE 命中才强制鉴权」） |
| G4 | **Fox 目录（目标态）** | 结构化 OpenAPI JSON **或** 业务元数据 → `webapi_catalog` → 接口目录 UI；**两轨**只要产出可解析 JSON 均可进入 | **P2 后**；现状仅 auth 轨 |
| G5 | **去生产硬编码** | `prior_agent_search` 内 **`_doc_hub_candidates` 与 `_official_probe`** 不再写死某一产品站 URL；枢纽只来自 `sources.json` / 通用 `_openapi_search` / 可选 `doc_hubs.json` | P3 |
| G6 | **精简不伤邻域** | 不改地图 discover、reverse_jobs、R5、REA、默认旗；公开四渠道既有回归不红 | 全程 |

### 0.2 非目标（本刀不做）

| 不做 | 原因 |
|------|------|
| 无 URL 时全网盲爬 | 先验是「候选 → 人点爬取」 |
| 把地图/SQL/REA 厂商逻辑一并通用化 | 另一条产品链；越权易误伤 |
| 在**核心代码**写死某厂商 LOGIN_PATHS/DOC_FETCH | 只允许出现在**项目** `连接配置/`（example 里厂商路径仅注释） |
| 强制所有公开预览都变 Fox 列表 | 仅结构化 API 文档；普通 Wiki/README 仍 Markdown |
| OAuth2 授权码浏览器跳转全家桶 | 可留扩展点；本刀 `bearer` + `json_login` |
| 改 `prior_structure` 中测试向启发正则、或删测试夹具里的示例 URL | **生产硬编码 ≠ 测试夹具**；夹具可用任意示例域名 |

### 0.3 最小 connect.env 配置集（G1 硬合同）

**鉴权能启动（缺一不可其一组）**

- `BASE_URL`（http/https）  
- 且下列之一：  
  - `API_TOKEN` / `BEARER_TOKEN` / `TOKEN`，或  
  - `LOGIN_URL` 或 `LOGIN_PATHS`，并具备可组登录体的字段（`LOGIN_BODY` 模板，或无模板时的默认 appSecret/password 体）

**有正文/Fox 的推荐（强烈建议，否则易 `thin_content`）**

- `DOC_FETCH` 和/或 `DOC_PATHS`（站点根通常不是文档页；代码已有此 hint）

---

## 1. 现状证据（规划依据 · 非猜测）

### 1.1 分流已存在（`prior_library.fetch_url`）

```text
load_connect_env
  → host 闸（sources ∪ 默认四渠道 ∪ connect BASE host）
  → resolve_fetch_plan
  → needs_connect_auth(url, env)?
        yes + 无 env → connect_env_missing
        yes + 有 env → connect_auth_fetch（webapi_auth）→ 可带 webapi_catalog
        no           → _execute_fetch_plan（raw_http | browser_md）
                       ※ 现状：此分支不调用 build_webapi_catalog（P2 补）
```

鉴权成功后仍可能走 `prior_expand` 跟有价值外链——**保持**；属公开扩抓，不改分流语义。

### 1.2 实测矩阵（2026-11-04 复测）

| 场景 | `needs_connect_auth` | 轨 |
|------|----------------------|-----|
| 公开 OpenAPI / GitHub + 空 env | False | 公开 |
| `http://10.1.2.3/...` + 空 env | True | 需 env |
| `http://192.168.x.x/...` / `127.0.0.1` + 空 env | True | 需 env |
| `http://58.210.201.106:8090/k3cloud` + 空 env | **False** | **公开（易空壳）** → G3a/B9 |
| 同上 + `BASE_URL` 同 host | True | 鉴权 |
| `https://erp.customer.com/api` + 空 env | False | 公开 |
| 同上 + BASE 命中 | True | 鉴权 |

Host 闸（`sources` 仅 `open.kingdee.com`）：

| URL | extra connect host | 结果 |
|-----|-------------------|------|
| github.com | 无 | PASS |
| openapi.open.kingdee.com | 无 | PASS |
| 58.210.201.106 | 无 | `host_not_in_sources` |
| 58.210.201.106 | `{58.210.201.106}` | PASS |

### 1.3 已知缺口（代码检索 · 2026-11-04）

| 缺口 | 位置 | 影响 |
|------|------|------|
| 登录 JSON 体写死 `acctID/appId/password/lcid`；**无** `LOGIN_BODY`/`AUTH_MODE` | `connect_auth_fetch` | 换系统字段名不同则登不上 |
| 成功判定含 `LoginResultType`/`IsSuccessByAPI` | `_success_payload` | 偏一类 ERP；保留作兼容并集 |
| catalog **仅** auth 返回；`prior_library` **不**调 `build_webapi_catalog` | `connect_auth_fetch` + `prior_library` | 公开 OpenAPI JSON 不进 Fox |
| FE Fox 条件 = `fetchMode===webapi_auth` **且** 有 apis | `PriorDeskPage.tsx` | 比「有 catalog 即显」更窄 |
| 关键词→产品站硬表 | `_doc_hub_candidates` **与** `_official_probe` | 搜索侧未通用 |
| `KINGDEE_*` 别名仍在读取链 | `prior_connect` / `connect_auth_fetch` | 兼容旧文件 OK；产品文案推通用键 |
| `login_paths_set` | `prior_connect.connect_status` | **已有**；本刀只需稳住/文档化 |
| `connect_auth_fetch.py` ≈ **585 行** | — | 超过旧「400 再拆」阈值；见 §5.3 |
| 双轨专用单测 / agent_search hub 单测文件 | `tests/` | **尚无** `test_fetch_dual_track.py`、`test_prior_agent_search.py` |

### 1.4 邻域隔离（误伤边界）

本刀**只读不改**：`catalog_jobs` · `reverse_jobs` · `r5_code_package` · `adapters/rea` · `map_discover`。  
**测试夹具**中的示例 URL（如 open.kingdee.com）允许保留，与**生产硬编码**区分。

---

## 2. 目标架构（定死）

> 下图为 **P2 完成后** 目标态。现状差异：Track B 尚不进入 CatalogPort。

```text
                    ┌─────────────────────────────────────┐
                    │         PriorDesk「爬取数据」          │
                    └─────────────────┬───────────────────┘
                                      ▼
                         prior_library.fetch_url
                                      │
              ┌───────────────────────┴───────────────────────┐
              │ needs_connect_auth ?                          │
              ▼                                               ▼
     Track A · 连接配置轨                          Track B · 公开轨
     connect_auth_fetch                            _execute_fetch_plan
     Auth（LOGIN_BODY / bearer / 默认体兼容）        raw_http | browser_md
              │                                               │
              ▼                                               ▼
     DOC_FETCH / 目标 URL                         响应若为 JSON 对象
              │                                               │
              └───────────────────┬───────────────────────────┘
                                  ▼
                        build_webapi_catalog（两轨共用）
                     openapi | business_meta | fallback
                                  │
                                  ▼
              preview.webapi_catalog.apis.length > 0
                     → WebApiFoxPreview（不强制 fetch_mode）
              否则 body_excerpt Markdown「原文」
```

**精简原则**：不新增第三套抓取引擎；禁止为每家系统复制一套 `fetch_url`。

---

## 3. 扩展点设计（可插拔 · 默认实现够用）

### 3.1 Auth（连接配置轨）— **P1 落地；下列键多为目标，编码前代码尚无 LOGIN_BODY**

| 键 | 含义 |
|----|------|
| `BASE_URL` | 站点根 |
| `AUTH_MODE` | 可选：`bearer` \| `json_login` \| `auto`（默认 auto） |
| `API_TOKEN` / `BEARER_TOKEN` | Bearer |
| `LOGIN_URL` 或 `LOGIN_PATHS` | 登录地址 |
| `LOGIN_BODY` | 可选 JSON 模板：`${USERNAME}` `${PASSWORD}` `${APP_ID}` `${APP_SECRET}` `${ACCT_ID}` `${LCID}` |
| `USERNAME` `PASSWORD` `APP_ID` `APP_SECRET` `ACCT_ID` `LCID` | 模板变量 |
| `DOC_FETCH` / `DOC_PATHS` | 鉴权后文档/元数据 |

**兼容（实现内）**：`KINGDEE_*` → 通用键；无 `LOGIN_BODY` 时沿用当前默认 body，保证现网项目 `connect.env`（可无 LOGIN_BODY）仍能登（B8）。

**成功判定**：现有并集（`success|ok|IsSuccessByAPI|LoginResultType|code∈{0,200}`）保留；`AUTH_OK_JSONPATH` 本刀可不实现。

### 3.2 Catalog（两轨共用）— **与现网代码一致的检测语义**

| 检测器 | 条件（与 `webapi_catalog.build_webapi_catalog` 一致） | 产出 |
|--------|------------------------------------------------------|------|
| `openapi` | 存在 `paths` 为 dict，**或** 根含 `openapi` / `swagger` | 每 path+method 一条 |
| `business_meta` | 可走到含 `Entrys` 且 (`Id`\|`FormId`) 的对象（含 `NeedReturnData`） | 首条=整包元数据树；其后每条 `Operations[]` 可点开观测（`kind=form_operation`，字段=Entrys 共用，不冒充独立 HTTP） |
| `fallback` | 其它 JSON 对象/数组 | 单条；`response_fields`=源 JSON 树（深度/扇出截断防卡，不改键名层级） |

扩展：有序检测器列表；**禁止** PriorDesk 按域名厂商分支。  
模块头注释「仅 webapi_auth」在 P2 改为「两轨共用」。

### 3.3 DocHub（搜索侧）— P3

优先级：

1. `sources.json` 的 `docs_url` / official host  
2. 通用 `_openapi_search`  
3. **删除生产硬表**：`_doc_hub_candidates` **与** `_official_probe` 内关键词→固定产品 URL  
4. 可选：`先验资料数据/meta/doc_hubs.json`（缺省忽略；本刀可不实现读写，只在 README 留 schema 一句）

---

## 4. 行为矩阵（编码验收表）

| # | 前置 | 操作 | 期望 |
|---|------|------|------|
| B1 | 无 connect.env | 爬取 github/raw 或公开文档 URL | 公开轨；不得 `connect_env_missing` |
| B2 | 无 connect.env | 爬取 `10.x` / `192.168` | `connect_env_missing` + 中文 detail |
| B3 | 满足 §0.3 最小集 + 建议 DOC_FETCH | 爬取 BASE_URL | `webapi_auth`；有 catalog 则 Fox |
| B4 | 有 env，LOGIN 错误 | 爬取 BASE_URL | `auth_failed` + detail |
| B5 | sources 含官网；connect 含 BASE | 爬取 BASE | host 闸 PASS（extra_hosts） |
| B6 | 公开轨拉到 OpenAPI JSON 正文 | 预览 | **P2 后** `webapi_catalog.apis≥1`，UI 可切接口目录（不要求 fetch_mode=webapi_auth） |
| B7 | 任意关键词 Agent 搜索 | inbox | **不得**再由代码注入写死的产品枢纽 URL（除非 sources / doc_hubs 登记） |
| B8 | 现网金蝶 connect.env（可无 LOGIN_BODY） | 爬取 | 仍登录成功 |
| B9 | 无 connect.env；URL=`http://58.x:port/...` 或公网业务域名 | 爬取 | 走公开轨（非 `connect_env_missing`）；若失败/薄页，detail 含「需登录则上传连接配置」类提示 |

---

## 5. 代码落点（精简 · 控文件面）

### 5.1 改 / 增（允许）

| 路径 | 动作 |
|------|------|
| `connect_auth_fetch.py` | `LOGIN_BODY` + auto；保留默认 body；G3a 薄页/失败 detail 提示（公开轨侧在 `prior_library` 亦可） |
| `webapi_catalog.py` | 稳定导出；注释改为两轨共用；可选 `CATALOG_NORMALIZERS` 列表钩子 |
| `prior_library.py` | 公开轨成功 JSON → `build_webapi_catalog`；B9 detail；分流注释区分现状/P2 |
| `prior_connect.py` | 稳住已有 `login_paths_set`；通用键文档化；别名仅映射 |
| `prior_agent_search.py` | 删除 `_doc_hub_candidates` **与** `_official_probe` 生产硬表 |
| `WebApiFoxPreview.tsx` / `PriorDeskPage.tsx` | 有 `webapiCatalog.apis.length` 即显 Fox（**去掉**对 `webapi_auth` 的强制依赖） |
| 项目 `连接配置/connect.env.example` + README | 通用键 + LOGIN_BODY 示例；厂商路径**仅注释** |
| `tests/test_fetch_dual_track.py`（新） | 锁 B1/B2/B3/B9 中可单测部分 |
| `tests/test_prior_agent_search.py`（新或扩） | 锁 B7：关键词不再注入硬编码枢纽 |
| 既有 `test_connect_auth_fetch` / `test_webapi_catalog` / host gate | 保持绿；B8 兼容 |

### 5.2 禁止本刀新建

- 新顶层目录、新「某厂商专用」模块文件名  
- 平行第二套 `fetch_url`  
- FE `if (hostname includes …)` 厂商分支  
- 借机大改地图/R5/REA  

### 5.3 模块边界

```text
connect_auth_fetch.py     # 对外仍 fetch_authenticated_markdown
  └─ 允许同文件内小函数收口；若 P1 后仍难读，可抽私有 _auth_helpers
     （阈值：现已 ~585 行，不以「禁止拆」阻碍可读性；禁止新包扩散）
webapi_catalog.py         # 唯一 Catalog 入口
```

---

## 6. 实施阶段（可停机 · 每阶段可回归）

| 阶段 | 内容 | 退出条件 |
|------|------|----------|
| **P0 基线** | 固化 B1/B2/B3/B8/B9 现状断言（B9 先锁「不误报 connect_env_missing」） | 基线绿 |
| **P1 Auth** | `LOGIN_BODY` + 默认体兼容；失败 detail | B3、B4、B8 |
| **P2 Catalog 两轨 + FE** | 公开 JSON → catalog；FE 按 apis 显 Fox；模块注释 | B1、B6；B9 detail 文案 |
| **P3 搜索去硬编码** | 删 hub **与** official_probe 硬表 | B7 + agent_search 单测 |
| **P4 文档** | example/README；本文状态 →「已落地」 | 人工过读 |

单阶段失败 → 停机。

---

## 7. 回归与门禁命令

```bash
cd docs/设计/agents-to-system-design/07-工程实现/后端-api
.venv/bin/python -m pytest \
  tests/test_prior_connect.py \
  tests/test_connect_auth_fetch.py \
  tests/test_webapi_catalog.py \
  tests/test_prior_fetch_plan.py \
  tests/test_prior_library.py::test_sources_host_gate_keeps_default_channels \
  -q
# P0/P2/P3 追加后必跑：
# tests/test_fetch_dual_track.py
# tests/test_prior_agent_search.py
```

前端烟测：B1 公开候选；B3 BASE_URL + Fox；B9 无 env 公网 IP（应公开轨 + 提示，非 connect_env_missing）。  
**禁止**本刀改 FactoryOS 根 gate stamp。

---

## 8. 风险与回滚

| 风险 | 缓解 |
|------|------|
| `LOGIN_BODY` 弄坏现网登录 | 无模板走旧默认 body；B8 必测 |
| 公开轨空 catalog 干扰 UI | 仅 `apis.length>0` 显示接口目录 |
| 删两处硬表后金蝶关键词 inbox 变少 | `sources.docs_url` 登记；不把硬表加回核心 |
| B9 文案被当成「判定改私有」 | 文档写死：判定不变，只增强失败/薄页提示 |
| host 闸过宽 | 不白名单全网 |
| 误删测试夹具 URL | §0.2：夹具保留 |

回滚：按 §5.1 文件 git 回退；用户 `connect.env` 不删。

---

## 9. 扩展性预留（本刀只留钩子）

1. Auth：`AUTH_MODE=oauth_device` 注释预留；不改 `fetch_url` 签名。  
2. Catalog：`CATALOG_NORMALIZERS` 有序列表。  
3. DocHub：`meta/doc_hubs.json` schema 一句（可选实现）。  
4. `DOC_FETCH` 上限：现 `_MAX_DOC_PAGES`；日后只调常量。  
5. 若未来要「无 env 也强制鉴权某公网 host」：新增显式配置，**禁止**静默把全部公网标成需登录。

---

## 10. 与现网项目配置关系

- 项目 `连接配置/connect.env`：项目数据；兼容无 `LOGIN_BODY` 的现文件（B8）。  
- example：通用键 + LOGIN_BODY 示范；厂商路径仅注释。  
- `07-工程实现/爬虫/.env`：本地样例，**非**运行时真源；真源 = 项目 `连接配置/connect.env`。

---

## 11. 开修检查清单

- [x] 用户已发开修口令  
- [x] P0 基线命令可跑  
- [x] 改动 ⊆ §5.1  
- [x] 不改地图/R5/REA  
- [x] 每阶段 §7 回归  
- [x] 生产硬编码删除范围含 hub **与** official_probe  
- [x] 测试夹具 URL 未误删  

---

## 12. 文档链接

- 爬虫引擎：[`../../../爬虫/落地方案.md`](../../../爬虫/落地方案.md)  
- GitHub 仓资产：[`../../../爬虫/GITHUB-仓资产全量落地方案.md`](../../../爬虫/GITHUB-仓资产全量落地方案.md)  
- 连接配置：[`../../../../工作区-workspace/项目组/金蝶云星空/连接配置/README.md`](../../../../工作区-workspace/项目组/金蝶云星空/连接配置/README.md)  
- 模块说明：[`README.md`](./README.md)  

---

**一句话**：双轨 P0–P4 **已落地**；空 sources 走默认四渠道即可用；平台无厂商硬表，项目配置自持；地图/REA 厂商解耦另案。

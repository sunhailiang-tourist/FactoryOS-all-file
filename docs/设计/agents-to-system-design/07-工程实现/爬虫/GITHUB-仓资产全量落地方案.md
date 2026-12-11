# GitHub 仓资产全量落地方案（模块独立 · 一次落地）

**日期**：2026-11-04  
**状态**：**已落地**（P0–P6；单元 `tests/github` + `test_fetch_url_github_bundle_path` 绿；`scripts/smoke_github.sh`）  
**目录真源**：本文件所在 `07-工程实现/爬虫/`（与 `arw_crawler` **并列**的独立包，不混进 Crawl4AI 浏览器抓取主链）  
**对接真源**：`后端-api` 仅 **一处委托缝**（`prior_library.fetch_url` 在 `channel∈{github}` 且人点爬取/入库时）  
**落盘真源（跟项目走）**：`项目组/{项目}/先验资料数据/library/GitHub/{owner}__{repo}/`  
**问题真源**：当前 GitHub 仓只 Resolve 到 `README.md`（`raw_http`），拿不到仓文档 + 代码资产；预览无法像 GitHub 一样展开目录、点文件浏览真实内容  

**开修口令**：已执行（「可以开始编码」）。实现见 `arw_github/` · `prior_github_adapter` · `GitHubRepoPreview`。

---

## 0.4 编码冻结决策（2026-11-04 用户确认 · 不可再开口）

| # | 议题 | 冻结结论 |
|---|------|----------|
| D1 | 预览未入库工件 | **A**：放在项目内 `先验资料数据/.cache/github/{owner}__{repo}/`（跟项目；入库时迁到 `library/GitHub/...`，可清缓存） |
| D2 | aux / 非白名单仓 | 人点「爬取数据」即 **全量**（文档树 + zipball + 可浏览）；不再因 tier=aux 默认只 README。噪声/`official_pending` 仍拒绝 |
| D3 | zip 体积 | **允许数百 MB 级**为正常。默认 `MAX_ZIP_BYTES=512MB`；仅超限才失败并给可读 `detail`（可配更高）。禁止用 80MB 误杀正常仓 |
| D4 | library_index | **A**：每个仓 **一条** docs（`kind=github_repo`），`rel_path` 指向 `library/GitHub/{owner}__{repo}/_meta.json`（或目录约定入口） |
| D5 | 点文件内容 | **必须拿到真实文件内容**（一期必做）：优先已物化 → 否则 **直接读 `_repo.zip` 内条目** → 再 fallback raw API。禁止「只能看摘要冒充打开」 |

**补钉（随冻结一并写死）**

- URL：凡 `channel=github` **一律进** `arw_github`；模块内再分 `repo` / `blob`（blob 单文件仍给真实内容）。  
- `fetch_mode=github_bundle` 时 **禁用** `prior_expand`。  
- `approve` / `fetch-url?commit_approved` 与预览爬取走 **同一委托缝**；`body_override` 与 bundle **互斥**（有 override 则不当 github 全量包）。  
- 入库：专用 `commit_github_bundle`（写目录 + zip + `_meta.json` + 单条 index）；**不**走文本 `upload` 2MB 全局上限。

---

## 0. 目标与非目标

### 0.1 目标合同（必须同时成立）

| ID | 合同 | 验收句 |
|----|------|--------|
| GH-G1 | **模块独立** | 全部策略落在 `爬虫/arw_github/`；`arw_crawler` / `prior_expand` / 官网 / OpenAPI / Fox / 鉴权轨 **行为不变** |
| GH-G2 | **人点即全量** | 人点爬取的 github 仓（非 noise / 非 official_pending）→ 文档树 + zipball；**aux 不降级**（D2） |
| GH-G3 | **文档 + 代码一并** | 文档物化 + zipball（**可数百 MB**）+ 文件树；点文件读 **真实内容**（D3/D5） |
| GH-G4 | **GitHub 式预览** | 左树展开/收起，点文件懒加载真实正文；有 `github_bundle` 才进此 UI |
| GH-G5 | **入库同构 · 跟项目** | 终态 `先验资料数据/library/GitHub/{owner}__{repo}/`；预览 `.cache/github/...`；index **一条仓文档**（D1/D4） |
| GH-G6 | **扩展在线** | Provider 可挂 Gitee；限流/配额/忽略可配置；禁止厂商 URL 硬编码进核心 |
| GH-G7 | **不伤邻域** | 非 github channel 单测全绿；它渠 `fetch_mode` 仍为 `raw_http`/`browser_md`/`webapi_auth` |

### 0.2 非目标（本刀不做）

| 不做 | 原因 |
|------|------|
| 改四渠道 **搜索** 排序/关键词 | 搜索仍 `prior_agent_search`；本模块只吃「已选定仓库 URL」 |
| 用 Crawl4AI 渲染整个 GitHub SPA 当正文 | 仓资产走 GitHub API + codeload，不走浏览器壳 |
| 全网盲爬所有 star 仓 | 仅人点「爬取数据」的已选候选 |
| 在线 IDE 编辑、PR、Actions | 只读资产 |
| 强制解压后全文检索引擎 | 一期树浏览 + 单文件读；检索可二期 |
| 改地图 / REA / 默认旗 / Fox 业务元数据逻辑 | 红线 |

### 0.3 全量资格（已按 D2 改写）

```text
eligible_full_bundle =
  channel == github
  AND kind != noise
  AND official_pending == false
  AND 人点「爬取数据」/ 批准入库触发   # 搜索阶段不预下载
```

- **tier/org_allowlist** 仍可用于 UI 标注「官方/辅助」，**不再**挡住全量下载。  
- 噪声与官网待确认：拒绝全量（与 E2 人闸一致）。  
- allowlist / `sources.github_orgs` 保留为**展示与后续策略扩展**，非本刀全量开关。

---

## 1. 架构（定死 · 隔离）

```text
PriorDesk「爬取数据」
        │
        ▼
prior_library.fetch_url
        │
        ├─ channel != github ──► 现有 Resolve / raw_http / browser_md / webapi_auth / expand
        │                         （一行都不进 arw_github）
        │
        └─ channel == github ──► arw_github.bundle.fetch_repo_bundle(...)
                                      │
                                      ├─ gate.eligible_full_bundle
                                      ├─ provider.GitHubApiProvider
                                      │     · meta / git tree / raw blob
                                      │     · zipball → 落盘
                                      ├─ index.build_tree_index
                                      └─ contract.GitHubBundleResult
```

**原则**：

- `arw_crawler` = 浏览器 Markdown 引擎（官网/Wiki/SPA）  
- `arw_github` = **仓资产引擎**（API + codeload）  
- 二者并列于 `爬虫/` 根下，**禁止**互相 import 业务；共享仅限标准库或极薄 `contract` 类型  

**后端委托缝（唯一允许改动的 prior 生产路径）**：

```python
# prior_library.fetch_url 内，plan.channel == "github" 且非 blob 单文件场景：
from arw_github import fetch_repo_bundle  # 或 subprocess/CLI 同合同
result = fetch_repo_bundle(...)
# 映射为 preview.github_bundle + 可选 markdown 摘要；commit 时写 library/GitHub/...
```

单文件 `github.com/.../blob/...`：**一律进模块**，`fetch_single_blob` 返回真实内容（D5）；禁止再走「只 README」旧终态。

**工件路径（D1）**

```text
预览：先验资料数据/.cache/github/{owner}__{repo}/   # _meta.json · _repo.zip · 可选物化
入库：先验资料数据/library/GitHub/{owner}__{repo}/  # 从 cache 迁入或重写；index 一条仓文档
```

---

## 2. 编码后目录树（爬虫根 · 一次建齐）

```text
07-工程实现/爬虫/
├── README.md
├── 落地方案.md                    # 现有浏览器爬虫（不变）
├── GITHUB-仓资产全量落地方案.md    # 本文件
├── arw_crawler/                   # 现有（禁止本刀大改）
├── arw_github/                    # ★ 本刀新建
│   ├── __init__.py                # 导出 fetch_repo_bundle, read_file, GitHubBundleResult
│   ├── __main__.py                # CLI：python -m arw_github <repo_url>
│   ├── README.md                  # 模块职责 / 非职责 / 合同
│   ├── contract.py                # dataclass ↔ dict（稳定 JSON 合同）
│   ├── gate.py                    # eligible_full_bundle（拒 noise/pending）
│   ├── provider/
│   │   ├── base.py                # Protocol: get_repo_meta, get_tree, get_raw, download_zipball
│   │   ├── github.py              # GitHub REST + codeload
│   │   └── gitee.py               # 二期 stub（接口在线，可 NotImplemented）
│   ├── fetch_bundle.py            # 编排：gate → tree → docs 物化 → zipball → 结果
│   ├── tree_index.py              # flat paths → 嵌套 tree 节点
│   ├── ignore.py                  # .gitignore 风格默认忽略（node_modules, .git 等）
│   ├── storage.py                 # 可选：纯路径助手（真正写盘仍可由 prior_library 调合同）
│   └── limits.py                  # 配额常量（单仓 zip 上限、单文件预览上限、树节点上限）
├── scripts/
│   └── smoke_github.sh            # 对公开小仓冒烟（可跳过需 token 用例）
└── tests/
    └── github/
        ├── test_gate.py
        ├── test_tree_index.py
        ├── test_contract.py
        ├── test_ignore.py
        └── test_fetch_bundle_mock.py  # httpx/urllib mock，无真网也可绿
```

**后端-api（薄适配 · 必建；禁止把策略搬回 prior_fetch_plan 长大）**：

```text
app/features/projects/prior_github_adapter.py
  # _ensure_arw_github_path（与 _ensure_arw_crawler_path 同根：…/07-工程实现/爬虫）
  # fetch_preview_bundle / commit_github_bundle / read_repo_file
  # controller 路由挂载 prior/github/file
```

`prior_fetch_plan._resolve_github`：可保留 URL 规范化；**执行抓取** 以 bundle 合同为准，禁止「只 README」成功终态。

**前端**：

```text
src/modules/projects/prior/GitHubRepoPreview.tsx  # 树 + 文件视图
PriorDeskPage：preview.github_bundle 存在则渲染该组件，否则旧逻辑
```

---

## 3. 稳定合同（API / 预览 / 落盘）

### 3.1 `GitHubBundleResult`（模块输出 · JSON）

```json
{
  "ok": true,
  "engine": "arw_github",
  "provider": "github",
  "source_url": "https://github.com/{owner}/{repo}",
  "resolved_url": "https://api.github.com/repos/{owner}/{repo}",
  "owner": "owner",
  "repo": "repo",
  "default_branch": "main",
  "eligible_full_bundle": true,
  "bundle_mode": "full|skipped",
  "skip_reason": null,
  "cache_rel_path": ".cache/github/{owner}__{repo}",
  "library_rel_path": "library/GitHub/{owner}__{repo}",
  "commit_sha": "abc1234",
  "tree": {
    "version": 1,
    "root": [
      {
        "name": "README.md",
        "path": "README.md",
        "type": "file",
        "size": 1200,
        "sha": "...",
        "previewable": true,
        "language": "markdown"
      },
      {
        "name": "src",
        "path": "src",
        "type": "dir",
        "children": []
      }
    ],
    "file_count": 42,
    "truncated": false
  },
  "files_materialized": [
    {"path": "README.md", "bytes": 1200, "sha256": "..."}
  ],
  "zipball": {
    "present": true,
    "rel_path": ".cache/github/{owner}__{repo}/_repo.zip",
    "bytes": 123456789,
    "content_type": "application/zip"
  },
  "markdown_summary": "# 仓摘要\n- owner/repo\n- branch\n- files: N\n",
  "error": null,
  "detail": null
}
```

入库后同一结构中 `zipball.rel_path` / `cache_rel_path` 改为 `library/GitHub/...`（见 §3.4）。

### 3.2 预览载荷（`fetch-url` 未 commit）

在现有 `preview` 上 **增量** 字段（旧客户端忽略即可）：

```json
{
  "preview": {
    "name": "{owner}__{repo}",
    "folder": "GitHub",
    "body_excerpt": "…markdown_summary 头…",
    "channel": "github",
    "fetch_mode": "github_bundle",
    "github_bundle": { "...GitHubBundleResult..." }
  }
}
```

`fetch_mode=github_bundle` 时：**禁止**再跑 `prior_expand`。

### 3.3 落盘布局（跟项目 · 与界面「GitHub」夹一致）

```text
先验资料数据/
  .cache/github/{owner}__{repo}/     # D1 预览态
  library/GitHub/{owner}__{repo}/  # 入库终态
        ├── _meta.json
        ├── _repo.zip                # 全量代码（可数百 MB）
        ├── README.md / docs/…       # 文档物化子集
```

**策略定死（一期 · D5）**：

1. **zipball 必落**到 cache（预览）→ 入库迁到 library。  
2. **树来自 Git Trees API**（recursive）。  
3. **点文件真实内容**：物化文件 → **zip 内读取（一期必做）** → raw API 兜底。  
4. **文档物化默认集**：`README*`、`docs/**`、根 `openapi/swagger.*` 等；其余点开时从 zip 取真实字节。  
5. **index**：单条 `github_repo` 文档指向该目录（D4）。  

全量代码以 zip 为权威资产；预览/浏览读真实文件，不整仓解压进 git 工作区。

### 3.4 入库：`commit_github_bundle`（专用 · 不走文本 upload）

**触发**：`fetch-url` 且 `commit_approved=true`，或 `approve` 候选且无 `body_override`。

**步骤（必须按序 · 失败可回滚）**：

```text
1. 校验 github_bundle.ok && bundle_mode==full && cache 目录存在且含 _meta.json + _repo.zip
2. dest = prior_root / library/GitHub/{owner}__{repo}/
3. 若 dest 已存在：整目录替换前先写 dest.bak.* 或直接 shutil.rmtree（同仓幂等覆盖，B6）
4. 将 .cache/github/{owner}__{repo}/ 迁入（move）或 copytree 到 dest
5. 更新 dest/_meta.json：library_rel_path、zipball.rel_path、committed_at、doc_id
6. library_index 写入/替换 **一条** docs：
   {
     "id": "doc_gh_{hash12}",
     "name": "{owner}__{repo}",
     "folder": "GitHub",
     "kind": "github_repo",
     "rel_path": "library/GitHub/{owner}__{repo}/_meta.json",
     "source_url": "https://github.com/{owner}/{repo}",
     "channel": "github",
     "fetch_mode": "github_bundle",
     "tier": <候选 tier 或 null>,
     "preview_kind": "github_repo",
     "mime": "application/x-arw-github-repo",
     "bytes": <zip bytes>,
     "content_sha256": <zip sha256>,
     "approved": true,
     "github": { "owner", "repo", "default_branch", "commit_sha" }
   }
7. append approvals: action=approve_ingest_github_bundle
8. 可选：删除 cache 副本（迁入则已无；copy 则 rm cache）
9. 任一步失败：不写 index 半条；保留 cache 供重试；返回 ok=false + detail
```

**禁止**：对该包调用现有 `upload(..., mime=text/markdown)`；**禁止**把 zip 塞进 2MB 文本通道。

### 3.5 读文件 API（懒加载 · 真实内容 · D5）

| 项 | 合同 |
|----|------|
| 方法 | `POST /api/v1/projects/{id}/prior/github/file` |
| Body | `{ "owner": "...", "repo": "...", "path": "src/a.py", "ref"?: "可选，默认 meta 内 commit" }` |
| 鉴权 | 与 prior 其它写/读相同 actor；先验旗 on |
| 路径闸 | `path` 禁止 `..`；只解析到本项目 `(.cache\|library)/GitHub/{owner}__{repo}/` 下 |
| SSRF | **禁止**用任意外网 URL 作读源；仅读本地物化/zip；raw API 仅当本地无该 member 且 host∈api.github.com/raw.githubusercontent.com |
| 读取序 | ① 目录内物化文件 ② `_repo.zip` 内 member（剥 codeload 根前缀 `{repo}-{sha}/`）③ raw API 兜底 |
| 返回 | `{ ok, path, language, content, encoding:"utf-8"\|"base64", truncated, bytes, source:"materialized"\|"zip"\|"raw_api" }` |
| 上限 | `MAX_PREVIEW_FILE_BYTES=2MB`；超限 `truncated=true`，仍返回真实文件前缀 |
| 二进制 | 非文本 → `encoding=base64` 或 `ok=false`+`detail=binary_not_previewable`（实现钉死：**图片等非文本返回不可预览，不伪造文本**） |

### 3.6 包加载（与 arw_crawler 对齐）

```text
prior_root_crawler = Path(__file__).resolve().parents[4] / "爬虫"
# 即 …/07-工程实现/爬虫 ，内含 arw_crawler/ 与 arw_github/

_ensure_arw_github_path():
  将 prior_root_crawler 加入 sys.path（同 _ensure_arw_crawler_path）

调用：
  from arw_github import fetch_repo_bundle, read_file_from_bundle
```

- `arw_github` **纯标准库 + urllib**（一期），**不**依赖 crawl4ai/playwright，故可与 API 同进程 import；不必强制爬虫 .venv 子进程。  
- 若未来加原生扩展，再复用 rpc 子进程模式；方案预留，一期不做。

---

## 4. 模块内流水线（`fetch_bundle`）

```text
1. parse_repo_url(url) → owner, repo, optional path/ref
2. gate.evaluate(kind, official_pending) → eligible（人点即全量；仅拒 noise/pending）
3. provider.get_repo_meta → default_branch, commit_sha
4. provider.get_git_tree(recursive=true)
5. ignore.apply → 过滤；树节点超限截断并 truncated=true（zip 仍按 D3 尽力下载）
6. tree_index.build(nested)
7. download zipball → `.cache/github/.../_repo.zip`（流式写盘，校验 size≤MAX_ZIP）
8. materialize_docs(选中路径)
9. assemble GitHubBundleResult（含 cache_rel_path）
10. read_file(path)：物化 → zip member → raw API
```

### 4.1 限额（`limits.py` · 可调 · D3）

| 项 | 默认 | 说明 |
|----|------|------|
| `MAX_ZIP_BYTES` | **512MB** | 数百 MB 正常；仅极端超限失败+detail；可用 env 调高 |
| `MAX_TREE_ENTRIES` | 8000 | 超出截断树展示，不取消 zip |
| `MAX_PREVIEW_FILE_BYTES` | 2MB | 单文件预览截断（仍是真实文件头/全文至上限） |
| `MAX_MATERIALIZE_FILES` | 80 | 文档预物化上限；其余走 zip 真实读取 |
| `HTTP_TIMEOUT_SEC` | 60 | 元数据 |
| `ZIP_DOWNLOAD_TIMEOUT_SEC` | 600 | 大包下载单独超时 |

### 4.2 Token

- 可选环境：`GITHUB_TOKEN` / 项目 `connect.env` 的 `GITHUB_TOKEN`（提高 rate limit）  
- **无 token 也必须能** 对小仓公开 API 工作；失败返回可读 `detail`  

---

## 5. 前端预览（GitHub 式）

### 5.1 交互合同

- 左：可折叠目录树（MUI TreeView 或自研 Accordion 树）  
- 右：当前文件只读查看（Markdown 渲染或 `<pre>` 代码；按 `language`）  
- 顶栏：`owner/repo@branch` · `full` · 下载 zip（cache/library 已落盘时可下）  
- **无** `github_bundle`：完全不挂载本组件  

### 5.2 性能

- 树节点虚拟化（文件数 > 500 时）  
- 文件内容按 path 缓存（会话内 Map）  
- 切换候选卸载树，避免串仓  

---

## 6. 对现有逻辑的「禁止清单」（保质隔离）

| 禁止 | 原因 |
|------|------|
| 在 `prior_expand` 里跟 GitHub 仓链去浏览器渲染整仓 | 与本模块重复且易重复正文 |
| 改 `MAX_TEXT_BYTES=2MB` 全局默认 | 只允许 github adapter 写 zip/大文件走专用 upload |
| 让 OpenAPI/官网预览共用 `GitHubRepoPreview` | 合同不同 |
| 在 `arw_github` import `connect_auth_fetch` / Fox | 反向依赖 |
| 搜索阶段预下载 zip | 太重；仅人点「爬取数据」 |

---

## 7. 扩展性设计（必须在线）

```text
RepoAssetProvider(Protocol)
  parse_url
  get_repo_meta
  get_tree
  get_file_raw
  download_archive

GitHubApiProvider  → 一期实现
GiteeApiProvider   → stub + 合同测试「未实现」
```

配置对象 `GitHubBundleConfig`（dataclass）：limits、ignore、materialize_globs、allowlist——**禁止**散落魔法数。

---

## 8. 落地切片（一次编码按序合并 · 仍属同一方案）

| 序 | 切片 | 交付 | 可合并条件 |
|----|------|------|------------|
| P0 | 合同 + tree_index + gate + 单测 | 无网可绿 | — |
| P1 | GitHubApiProvider mock + fetch_bundle | CLI 对 mock 仓 | P0 |
| P2 | `prior_github_adapter` + fetch 委托 + 禁用 expand + preview.github_bundle | 非 github 回归全绿 | P1 |
| P3 | cache 落盘 + `commit_github_bundle`（§3.4）+ 单条 index | `library/GitHub/` 可见 | P2 |
| P4 | `POST .../prior/github/file`（§3.5）+ zip 内读真实内容 | B4 绿 | P3 |
| P5 | `GitHubRepoPreview` 树+点文件 | 人眼验收 | P4 |
| P6 | smoke_github.sh + README 互链；状态改「已落地」 | P5 |

**要求**：编码期按 P0→P6 推进，但 **方案一次批准备齐**；不允许先只做 README 又回退合同。

---

## 9. 验收矩阵

| # | 场景 | 期望 |
|---|------|------|
| B1 | `channel=official` 爬取 | **不**调用 arw_github；行为与改前一致 |
| B2 | github aux 人点爬取 | `bundle_mode=full`；有 zip+树（D2） |
| B3 | zip 100～300MB 级仓 | 允许成功；仅 >512MB（默认）失败+detail（D3） |
| B4 | 预览点未物化 `.py` | 返回 **zip 内真实内容**（D5） |
| B5 | 入库 | 落在 `library/GitHub/{owner}__{repo}/`；index **一条**；cache 可清 |
| B6 | 同仓二次爬取 | 幂等覆盖 meta/zip；不污染其它 folder |
| B7 | 无 GITHUB_TOKEN 公开小仓 | 可成功或 detail 可读，禁止空成功 |
| B8 | channel=official | 不进 arw_github；不写 `.cache/github` |

---

## 10. 风险与对策

| 风险 | 对策 |
|------|------|
| API rate limit | token；缓存 meta/tree；失败提示 | 
| 超大仓（>512MB 默认） | 失败+detail；可配高限；树可截断但优先保住 zip |
| 密钥进 zip | ignore 敏感名；不在预览打印 token |
| 路径穿越 | 所有 path `resolve` 在仓根下 |
| 工作区被巨仓拖垮 | 默认不把全量解压进 library，只 zip + 文档子集 |

---

## 11. 与「浏览器爬虫落地方案」的边界一句话

- **官网 / Wiki / SPA** → `arw_crawler`（Markdown）  
- **GitHub /（二期）Gitee 仓资产** → `arw_github`（树 + zip + 懒加载文件）  
- Prior 台只做渠道委托，**不在 prior_library 内复制第二套 GitHub 策略**

---

## 12. 确认清单（开修前）

- [x] D1～D5 冻结（预览 cache · 人点全量 · 数百 MB zip · 单条 index · 真实读文件）  
- [x] 最终入库跟项目：`先验资料数据/library/GitHub/`  
- [x] §3.4 commit / §3.5 file API / §3.6 包加载 已补齐  
- [x] 用户已确认方案全文  
- [x] 开修口令已下达（可以开始编码）

---

## 13. 据此全盘落地就绪结论（方案自检）

| 检查项 | 状态 |
|--------|------|
| 产品目标（文档+代码+树浏览+跟项目 GitHub 夹） | 已覆盖 GH-G1～G7 + D1～D5 |
| 模块隔离（不伤官网/Fox/expand/鉴权） | 已写死委托缝与禁止清单 |
| 预览工件生命周期 | `.cache` → `library` 已定义 |
| 入库与现网 2MB/单文件冲突 | 专用 commit，不走 upload |
| 点文件真实内容 | zip 内读为一期，API 合同完整 |
| 包导入 | 与 arw_crawler 同根 path |
| 验收可测 | B1～B8 + P0～P6 |

**结论：P0–P6 已编码落地**（Gitee 实现与全文检索仍属非目标）。  
验收：`bash scripts/smoke_github.sh`；后端 `.venv/bin/python -m pytest tests/test_prior_library.py::test_fetch_url_github_bundle_path`。

---

**修订记录**

| 日 | 说明 |
|----|------|
| 2026-11-04 | 初稿：模块独立于 `爬虫/arw_github`；全量合同 GH-G1～G7；P0–P5 一次落地切片 |
| 2026-11-04 | §0.4 冻结 D1–D5；全量资格改人点即全量；zip 默认 512MB；zip 内读文件改一期必做 |
| 2026-11-04 | 补 §3.4 commit、§3.5 file API、§3.6 加载；切片扩至 P6；§13 就绪结论 |
| 2026-11-04 | 用户确认方案；状态→方案已确认，待「可以开始编码」 |
| 2026-11-04 | 开修编码 P0–P6：`arw_github` + adapter + file API + `GitHubRepoPreview`；状态→**已落地** |

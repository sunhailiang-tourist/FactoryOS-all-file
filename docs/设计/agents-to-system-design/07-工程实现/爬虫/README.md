# 爬虫 — 先验资料台强力抓取（Crawl4AI + Playwright）

**是什么**：ARW 先验预览/入库的 **浏览器级正文抓取** 独立工程；输出 **可读 Markdown**，禁止把页面 HTML 壳当成功正文。  
**不是什么**：全网爬虫产品、地图/逆向主链、替代四渠道搜索（搜索仍在 `后端-api` prior_agent_search）。  
**状态**：**编码已落地**（Crawl4AI+Playwright · 已对接 `prior_library.fetch_url`）。

## 技术方案组合（定死）

| 层 | 选型 | 作用 |
|----|------|------|
| 渲染引擎 | **Playwright / Chromium** | 执行 JS、跟跳转，打穿 SPA/入口壳 |
| 抓取封装 | **Crawl4AI**（Apache 2.0） | `arun` → 去壳 **fit_markdown** / markdown |
| 本仓库适配 | `arw_crawler` | 壳页拒绝 · CLI · `service` 探活/拉起 · 对接 `fetch-url` |
| 明确不用作主路径 | 裸 `urllib` GET、Scrapy（无 JS）、Firecrawl 全家桶（偏重） | — |

**成功定义**：正文为可读 Markdown/纯文本，且通过壳页检测。  
**失败定义**：跳转壳 / GitHub 壳 / 过短 / 爬取异常 → `ok=false`，调用方须当 `fetch_failed`。

## 子路径（编码后目标树）

| 路径 | 用途 |
|------|------|
| `README.md` | 本说明（真源索引） |
| `落地方案.md` | 浏览器 Markdown 爬虫（Crawl4AI）编码蓝图 |
| `GITHUB-仓资产全量落地方案.md` | **GitHub 仓资产**独立模块蓝图（**已落地** · 文档树+zip+树形预览） |
| `arw_crawler/` | 包：fetch · shell_detect · service · CLI |
| `arw_github/` | 仓资产：**已落地** gate · provider · tree · bundle · zip 内读文件 |
| `scripts/` | setup / `smoke.sh` / `smoke_github.sh` |
| `tests/` | 壳检测 · service 探活合同 · `github/` |
| `requirements.txt` | 依赖钉死 |

## 一步使用（编码验收后）

```bash
cd docs/设计/agents-to-system-design/07-工程实现/爬虫
bash scripts/setup.sh
source .venv/bin/activate
python -m arw_crawler "https://example.com"
bash scripts/smoke.sh
# GitHub 仓资产（独立模块 · 不伤 arw_crawler）
bash scripts/smoke_github.sh
python -m arw_github "https://github.com/octocat/Hello-World" --out /tmp/arw_gh_cache
```

返回合同见 [`落地方案.md`](./落地方案.md) §4；仓资产见 [`GITHUB-仓资产全量落地方案.md`](./GITHUB-仓资产全量落地方案.md) · [`arw_github/README.md`](./arw_github/README.md)。

## 与先验资料台关系

- **产出落点**仍是 `工作区-workspace/项目组/{系统}/先验资料数据/`（inbox→library）。  
- 本目录 = **抓取引擎**；`prior_library.fetch_url` 已对接本包。  
- **UX 门禁**：真搜/预览前 `GET …/prior/crawler/status`；未就绪弹窗 → `POST …/prior/crawler/start`（loading →「拉起成功」）再继续。  
- 官网仍须人 `confirm_official`；host / 旗 / 2MB 闸仍在 API 层。  
- **与 Agent 渠道/分类结合（设计）**：**Resolve-then-Fetch** — 渠道智慧在 API Resolve 层，本包仍只吃 URL→Markdown；真源见  
  [`架构落地-优化步骤-先验Agent渠道分类与爬虫结合方案.md`](../../02-技术架构/架构落地-优化步骤-先验Agent渠道分类与爬虫结合方案.md)。

## 门禁

- 默认不改 `ARW_PRIOR_*`；不碰 `reverse_jobs` / 地图。  
- 禁止把 `shell_rejected` 正文入库当成功。  
- **先确认本 README + 落地方案 → 再编码**；编码后跑 smoke + pytest + 先验 oneshot 不回退。

## 文档

- [`落地方案.md`](./落地方案.md) — 完整落地步骤（编码唯一蓝图）  
- 策略背景：`../../02-技术架构/架构落地-优化步骤-先验工作台人眼路径真抓与写死分类修复策略.md`

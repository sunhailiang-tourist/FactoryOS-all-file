# arw_github — GitHub 仓资产引擎

**是什么**：先验资料台 GitHub 渠道的独立仓资产模块（文档树 + zipball + 真实读文件）。  
**不是什么**：浏览器 Markdown 爬虫（见 `arw_crawler`）；不改官网/OpenAPI/Fox。  
**状态**：**已落地**（P0–P6）  
**真源**：[`../GITHUB-仓资产全量落地方案.md`](../GITHUB-仓资产全量落地方案.md)

## 职责

- 人点爬取 → `fetch_repo_bundle` → `.cache/github/{owner}__{repo}/`
- 点文件 → `read_file_from_bundle`（物化 → zip 内 → raw API）
- 入库由后端 `prior_github_adapter.commit_github_bundle` 迁到 `library/GitHub/`
- 前端 `GitHubRepoPreview` + `POST …/prior/github/file` 懒加载真实正文

## 非职责

- 四渠道搜索、鉴权 WebAPI、prior_expand、Fox 目录

## 入口

```python
from arw_github import fetch_repo_bundle, read_file_from_bundle
```

```bash
cd ..   # 爬虫根
source .venv/bin/activate
python -m arw_github https://github.com/owner/repo --out /tmp/cache
bash scripts/smoke_github.sh
pytest -q tests/github/
```

## 对接

| 侧 | 路径 |
|----|------|
| 后端委托缝 | `后端-api/.../prior_github_adapter.py`（仅 `channel=github`） |
| 前端预览 | `前端-web/.../prior/GitHubRepoPreview.tsx` |

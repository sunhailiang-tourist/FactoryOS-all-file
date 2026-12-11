# adapters/browser_use

browser-use（开源 AI 浏览器 Agent）适配目录。**PLAT-BU-v1.0.2** 已落地：Chrome/CDP 自主摸路 Port + 轨迹 + REA 中转建仓。

| 子路径 | 用途 |
|--------|------|
| `port.py` | BrowserExplorePort：start/status/cancel/fetch_artifact |
| `infra_gate.py` | CDP + LLM HTTP 预检 |
| `session_broker.py` | CDP 独占锁 + Browser(cdp_url)（禁 Cloud 默认） |
| `phase_runner.py` | enter→enumerate→crud；`mode=ultrafast` |
| `trace_writer.py` / `schemas.py` | ExploreTrace 组装与校验 |
| `transfer_staging.py` | 叶盘 `rea_transfer/` 投影 |
| `rea_transfer/` | **与 REA 对接中转站**（本版只建仓，不调 REA） |
| `初期落地计划.md` | 执行备忘 |

## 边界

- **负责**：Chrome 附着、CRUD 摸路、结构化 `explore_trace.json`。
- **不负责**：REA scenario（另轮）；Cloud `Browser()` 默认。
- **钉版本**：`browser-use==1.0.2`（见 `requirements-browser-use.txt`）。
- **模型默认**：`provider=cursor` = **与 Cursor 共用 BYOK**（同一把 `OPENAI_API_KEY`，可选同一 `OPENAI_BASE_URL`）。  
  Cursor 订阅私有模型无公开 HTTP，不能直连；共用的是 Settings 里那把 OpenAI 兼容 Key。

## 默认行为

- **默认开**：`ARW_BROWSER_EXPLORE_ENABLED` 缺省为开；仅显式 `0` / `.env ENABLED=0` 关闭。
- **默认介入业务**：叶逆向 `run_leaf_reverse_pipeline` 收尾调用 `kick_for_leaf`（失败不挡逆向）。
- **执行模型**：`start()` 拉起 **独立子进程** `python -m adapters.browser_use.job_worker <job_id>`（`start_new_session`），父进程退出 Job 仍跑；心跳 + pid 探活回收僵尸 `running`。日志：`meta/browser_explore/jobs/<id>.worker.log`。

## LLM 配置（适配器旁 `.env`）

```bash
ENABLED=1
LLM_MODEL=glm-5.3-flash
BASE_URL=https://open.bigmodel.cn/api/paas/v4
API_KEY=...
```

```bash
pip install -r requirements-browser-use.txt   # browser-use==1.0.2
```

## HTTP

- `POST /api/v1/browser-explore/jobs`
- `GET  /api/v1/browser-explore/jobs/{id}`
- `POST /api/v1/browser-explore/jobs/{id}/cancel`
- `GET  /api/v1/browser-explore/jobs/{id}/artifact`

## 变更纪律

- 改本目录跑：`pytest tests/test_browser_explore_plat_bu.py`
- 平台真源：`../../../02-技术架构/browser-use-Chrome自主摸路平台落地方案-2026-11-12.md`

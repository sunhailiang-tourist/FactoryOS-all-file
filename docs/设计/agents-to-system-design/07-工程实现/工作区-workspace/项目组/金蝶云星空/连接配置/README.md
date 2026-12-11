# 连接配置

项目 WebAPI / 需登录站点鉴权真源。与「系统规则文档」「先验资料数据」分离。

| 文件 | 用途 |
|------|------|
| `connect.env` | 运行时密钥（上传生成；勿提交） |
| `connect.env.example` | 通用字段模板（厂商路径仅注释） |
| `.gitignore` | 忽略密钥文件 |

## 最小配置（可开抓）

1. `BASE_URL`（http/https）
2. 其一：`API_TOKEN` / `BEARER_TOKEN`，或 `LOGIN_URL`/`LOGIN_PATHS` + 账密字段（可用 `LOGIN_BODY` 模板）
3. 建议：`DOC_FETCH` / `DOC_PATHS`（否则站点根常只有薄页）

## 用法

1. 先验资料台上传 `.env`，或复制 example 为 `connect.env` 后填写。
2. 「填入 BASE_URL 到预览」→「爬取数据」：同 host / 内网走鉴权轨。
3. 无连接配置时，Agent 搜到的**公开** URL 仍可直接爬（公开轨）。
4. HTTP 状态接口只回掩码，不回显 Password / AppSecret。

## 门禁

改连接配置契约见：`后端-api/app/features/projects/PRIOR-WEBAPI-双轨通用性-落地方案.md`

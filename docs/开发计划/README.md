# 开发计划系统

> 北极星：围绕目标只做有价值的事 · 成本清晰 · 努力可见 · 利益分配有数据支撑

## 封存

旧版纯前端 SPA 已封存：`_archive/v1-timeline/`（九宫格 + 任务时间线）。**勿改封存目录。**

## 结构

| 路径 | 说明 |
|------|------|
| `web/` | Vite 前端（首页九宫格视觉保留；项目内 = 成长树管理） |
| `server/` | 轻 Node + SQLite（账号 / 树 / 周计划 / 协助 / 任务 / 贡献度） |
| `data/app.sqlite` | 运行时库（gitignore） |
| `方案-开发计划系统.md` | 终审方案 |

## 启动

```bash
# 终端 1
cd docs/开发计划/server && npm install && npm run dev

# 终端 2
cd docs/开发计划/web && npm install && npm run dev
```

浏览器打开 Vite 地址（默认 `http://127.0.0.1:5173`，API 代理到 `:8790`）。首次访问创建超管。

路由：`/` 项目列表首页 · `/projects/:id` 独立项目页。贡献度并入「团队权重结构」（人排名 / 事儿排名）。

可选：`npm run migrate:json --prefix server` 导入根目录或封存的 `data.json`。

生产：`npm run build --prefix web` 后 `npm start --prefix server`（托管 `web/dist`，端口 8790）。

# 宏观布局存储方案（防丢）

## 你的钉版（2026-09-20 手动修好）

| 文件 | 作用 |
|------|------|
| `macro-layout.golden.json` | **黄金副本** · `pinned:true` · chmod 444 · 「恢复黄金版」只读这里 |
| `macro-layout.json` | **live** · 日常拖拽自动写 |
| `backups/macro-layout-20260920-pin-user-manual-final.json` | **永久备份** · 文件名含 `pin`/`user-manual` · 永不轮转删除 |
| `backups/macro-layout-20260920-092029-user-manual.json` | 同内容第二份永久备份 |

## 加载优先级

1. 磁盘 `macro-layout.json`（跨会话真源；**优先于** localStorage）
2. localStorage `ax-buddy-macro-layout-v9`（仅无磁盘时）
3. `macro-layout.golden.json`（点「恢复黄金版」）
4. `src/modules/macro/graph.ts`（代码兜底，已与黄金坐标对齐）

## 写入纪律

- **禁止**用 `layoutGeneration` 作废用户已落盘布局
- schema≥5：快照边 = 完整真源，不把 `graph.ts` 缺边补回
- 拖拽 **不再** `reparentByContainment`（RAG/人/自定义可故意脱出容器）
- 页面加载 **不再**立刻回写磁盘（防脏内存冲钉版）
- PUT `/__layout/macro/golden` **必须** `confirmPin:true`
- live 写入节点数 **不得低于** 黄金节点数
- 每次写 live 前自动备份到 `backups/`（最多 30 份普通备份）

## 开发服务器

插件改动后必须 **重启 Vite**（`configureServer` 不热更）。若 5173 仍是旧进程，请关掉后只留一个：

```bash
cd docs/设计/agent-design/技术架构设计/product-flow-studio
npx vite --host 127.0.0.1 --port 5173
```

浏览器请 **硬刷新**（清掉旧 localStorage 脏缓存可选：DevTools → Application → Local Storage → 删 `ax-buddy-macro-layout-*`）。

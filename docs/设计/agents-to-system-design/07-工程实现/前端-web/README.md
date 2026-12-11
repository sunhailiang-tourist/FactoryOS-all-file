# 前端-web（D2）

**是什么**：ARW Web 控制台 —— React + MUI + `FRONTEND_MODULE_REGISTRY` 自动路由。  
**不负责**：业务执行器实现；证据采集本体。

## 子路径

| 路径 | 用途 |
|------|------|
| `src/platform/` | 信封客户端 · registry 组装 |
| `src/modules/<id>/pages/` | 页面 + routeMeta（契约约定） |
| `src/generated/` | 由状态码 yaml 生成的常量（禁止手改） |

## 门禁

```bash
npm install && npm run dev
# IT 角色可见壳菜单；路由由 registry 驱动
```

## 文档

`03-机读契约/前端自动路由.md` · 产品规格 §11 IA

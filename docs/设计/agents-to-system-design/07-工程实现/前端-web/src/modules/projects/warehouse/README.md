# 资料仓库（项目级总仓 · UI 壳）

**一句话**：项目已梳理/已分析资料的**只读观察入口**；本目录高内聚，不接管抓取、预核、先验资料台、逆向。

## 边界

| 负责 | 不负责 |
|------|--------|
| 仓面入口、槽位一览、横向 Tab、只读观察面板 | 改 `discover` / L1 / PriorDesk / reverse / REA Job |
| `warehouseApi` → `/warehouse/*` | 写盘、入库、爬取、清空 library |
| 与地图仅「返回」RouterLink | import `priorApi` 或改对方业务状态 |

## 路径

- 路由：`/projects/:id/warehouse`
- 页面：`../pages/WarehousePage.tsx`
- 槽位真源：`slotCatalog.ts`（一览表，暂不动）
- 分区真源：`sectionPanels.ts`
- 只读客户端：`warehouseApi.ts`
- 先验枢纽：`PriorHubPanel.tsx`（子 Tab：网络材料 / 规则文档 / 补充资料）
- 网络材料：`PriorLibraryPanel.tsx`；规则/补充：`SideDocsPanel.tsx`
- SQL识库枢纽：`SqlHubPanel.tsx`（子 Tab：全量功能抓取 / SOP功能预核 / 完整sql结构）
- 预核观察：`SopPrecheckPanel.tsx`（叶列表=Meta 真源；汇总壳分栏；不跑 Job）
- 结构导出面板：`SqlSchemaPanel.tsx`（空态「导出全库表结构」· 全屏 loading）

## 变更纪律

- 新增槽位只改 `slotCatalog.ts`；新增分区只改 `sectionPanels.ts`。
- 禁止为「方便」去改 MapPage / PriorDesk / catalog_jobs / `priorApi`。
- 只读/结构导出一律走 `warehouseApi` → 后端 `features/warehouse`；结构导出不得触发抓取。

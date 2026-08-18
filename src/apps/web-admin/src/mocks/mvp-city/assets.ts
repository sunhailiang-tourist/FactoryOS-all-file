/**
 * 模块：src/apps/web-admin/src/mocks/mvp-city/assets.ts
 * 作用：资产包演示数据
 * 怎么用：mvpCityCatalog.assets
 * 解决：资产沉淀/复用 Mock 真源
 * 上游：types.ts
 * 下游：index.ts · asset-hub（后续 Step）
 * 关联：M-02
 */
import type { MvpAssetPack } from "./types";

export const MVP_ASSETS: readonly MvpAssetPack[] = [
  {
    id: "pack-d1-work-report",
    name: "D1 报工通病包",
    version: "1.2.0",
    systems: ["dingtalk", "kingdee"],
    sourceTenantId: "tenant-duo-dingtalk-kingdee",
  },
] as const;

/**
 * 模块：src/apps/web-admin/src/mocks/mvp-city/systems.ts
 * 作用：租户已接系统清单
 * 怎么用：getSystemsForTenant
 * 解决：接入健康展示数据
 * 上游：tenants.ts
 * 下游：index.ts
 * 关联：M-08
 */
import type { MvpSystem } from "./types";

export const MVP_SYSTEMS: readonly MvpSystem[] = [
  {
    id: "sys-duo-dingtalk",
    tenantId: "tenant-duo-dingtalk-kingdee",
    vendor: "dingtalk",
    displayName: "钉钉",
    status: "online",
  },
  {
    id: "sys-duo-kingdee",
    tenantId: "tenant-duo-dingtalk-kingdee",
    vendor: "kingdee",
    displayName: "金蝶云星空",
    status: "shadow",
  },
  {
    id: "sys-five-dingtalk",
    tenantId: "tenant-multi-five",
    vendor: "dingtalk",
    displayName: "钉钉",
    status: "online",
  },
  {
    id: "sys-five-kingdee",
    tenantId: "tenant-multi-five",
    vendor: "kingdee",
    displayName: "金蝶",
    status: "online",
  },
  {
    id: "sys-five-mes",
    tenantId: "tenant-multi-five",
    vendor: "mes",
    displayName: "MES",
    status: "online",
  },
  {
    id: "sys-five-wms",
    tenantId: "tenant-multi-five",
    vendor: "wms",
    displayName: "WMS",
    status: "online",
  },
  {
    id: "sys-five-qms",
    tenantId: "tenant-multi-five",
    vendor: "qms",
    displayName: "QMS",
    status: "online",
  },
] as const;

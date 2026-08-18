/**
 * 模块：src/apps/web-admin/src/config/modules/city/registry.ts
 * 作用：city domain 功能开关子表
 * 怎么用：enabled 控制城市演示壳；glob 聚合
 * 解决：城市模块可整体灰度
 * 上游：config/registry.ts
 * 下游：后续路由消费
 * 关联：config/contracts/README.md · plan Step2
 */
import type { ConfigModuleEntry } from "@/config/types";

export const CONFIG_MODULE_ENTRIES: ConfigModuleEntry[] = [
  {
    id: "city.shell",
    enabled: true,
    summary: "MVP 城市/租户演示壳与首页",
  },
];

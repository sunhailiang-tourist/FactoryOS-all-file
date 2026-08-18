/**
 * 模块：src/apps/web-admin/src/config/modules/platform/registry.ts
 * 作用：platform domain 功能开关子表
 * 怎么用：enabled 控制平台管理端壳；glob 聚合
 * 解决：平台端可整体灰度
 * 上游：config/registry.ts
 * 下游：后续路由消费
 * 关联：config/contracts/README.md · plan Step2
 */
import type { ConfigModuleEntry } from "@/config/types";

export const CONFIG_MODULE_ENTRIES: ConfigModuleEntry[] = [
  {
    id: "platform.shell",
    enabled: true,
    summary: "MVP 平台管理端壳",
  },
];

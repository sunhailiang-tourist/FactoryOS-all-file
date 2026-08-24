/**
 * 模块：src/apps/web-admin/src/api/functions/auth-login/registry.ts
 * 作用：auth-login API 子表（本模块无 HTTP；登录本地映射）
 * 怎么用：登记 id/method/path/fn
 * 解决：端点与实现文件 harness 可追踪
 * 上游：pages/auth-login
 * 下游：api/functions/auth-login/×.fn.ts
 * 关联：pages/auth-login/contracts/README.md
 */
import type { ApiRegistryEntry } from "@/api/registry.types";

export const API_MODULE_ENTRIES: ApiRegistryEntry[] = [];

/**
 * 模块：src/apps/web-admin/src/router/prefetch.ts
 * 作用：导航意图预取 — Query + route chunk
 * 怎么用：StudioNavLink onMouseEnter / onFocus
 * 解决：切页 P95 感知延迟
 * 上游：ROUTE_REGISTRY · QueryClient
 * 下游：侧栏 Link
 * 关联：ENGINEERING.md §10 S4
 */
import type { QueryClient } from "@tanstack/react-query";
import { getStudioFlows } from "@/api/functions/studio-shell";
import { studioKeys } from "@/api/query/keys";
import { ROUTE_REGISTRY } from "@/router/registry";

/**
 * 功能：预取 Studio flows Query。
 * 业务含义：侧栏悬停时提前拉六步清单。
 * 上游：StudioNavLink。
 * 下游：getStudioFlows。
 */
export function prefetchStudioFlows(queryClient: QueryClient): void {
  void queryClient.prefetchQuery({
    queryKey: studioKeys.flows(),
    queryFn: getStudioFlows,
  });
}

/**
 * 功能：预取路由 lazy chunk。
 * 业务含义：按 module-id 提前加载页面包。
 * 上游：prefetchStudioNavigation。
 * 下游：ROUTE_REGISTRY.lazy。
 */
export function prefetchRouteChunk(moduleId: string): void {
  // 业务：按 moduleId 找 lazy 并触发动态 import
  const entry = ROUTE_REGISTRY.find((r) => r.moduleId === moduleId);
  if (entry) {
    void entry.lazy();
  }
}

/**
 * 功能：Studio 导航预取组合入口。
 * 业务含义：flows + 目标页 chunk 一并预热。
 * 上游：StudioNavLink。
 * 下游：prefetchStudioFlows · prefetchRouteChunk。
 */
export function prefetchStudioNavigation(
  queryClient: QueryClient,
  moduleId?: string,
): void {
  prefetchStudioFlows(queryClient);
  if (moduleId) {
    prefetchRouteChunk(moduleId);
  }
}

/**
 * 模块：src/apps/web-admin/src/layout/modules/platform/PlatformShellLayout.tsx
 * 作用：平台治理壳 — 接入统一五域 AxAppShell
 * 怎么用：layout/modules/platform/registry 登记；layoutId=platform
 * 解决：与城市壳同一套侧栏，不再另起一套顶栏
 * 上游：AxAppShell
 * 下游：platform-tenants
 * 关联：plan Step2 · V-03
 */
import { Outlet } from "react-router-dom";
import { AxAppShell } from "@/components/ax-shell";

/**
 * 功能：平台域壳。
 * 业务含义：平台治理是五域之一，不是另一套产品。
 * 上游：router layoutId=platform。
 * 下游：Outlet。
 */
export function PlatformShellLayout() {
  // 业务：平台页不渲染城市四象限
  return (
    <AxAppShell>
      <Outlet />
    </AxAppShell>
  );
}

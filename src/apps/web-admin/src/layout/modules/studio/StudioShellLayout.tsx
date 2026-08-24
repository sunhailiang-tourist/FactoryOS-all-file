/**
 * 模块：src/apps/web-admin/src/layout/modules/studio/StudioShellLayout.tsx
 * 作用：Integration Studio 壳 — 五域侧栏 + 页内六步轨 + 动画 Outlet
 * 怎么用：layout/modules/studio/registry 登记 component
 * 解决：六步不再当全局导航；产业连接是五域之一
 * 上游：AxAppShell · StudioShellSidebar · StudioAnimatedOutlet
 * 下游：pages studio 系列 · rbac/core/RbacGuard
 * 关联：plan Step2 · V-03
 */
import Box from "@mui/material/Box";
import { Suspense } from "react";
import { getActorContext } from "@/api/request";
import { AxAppShell } from "@/components/ax-shell";
import { StudioSidebarSkeleton } from "@/components/skeletons";
import { StudioAnimatedOutlet } from "./StudioAnimatedOutlet";
import { StudioShellSidebar } from "./StudioShellSidebar";
import { RbacGuard } from "@/rbac/core/RbacGuard";
import { RBAC_DOMAIN } from "@/rbac/modules/studio/registry";

/**
 * 功能：Studio 域壳。
 * 业务含义：左侧五域；六步只在本页工作区，名序不改。
 * 上游：router layoutId=studio。
 * 下游：StudioAnimatedOutlet。
 */
export function StudioShellLayout() {
  // 业务：全局只暴露「产业连接」；Connect→Export 仍是页内轨
  const actorRole = getActorContext().role;

  return (
    <RbacGuard domain={RBAC_DOMAIN} role={actorRole}>
      <AxAppShell>
        <Box
          mb={2}
          sx={{
            border: "1px solid",
            borderColor: "divider",
            borderRadius: 1,
            bgcolor: "background.paper",
          }}
        >
          <Suspense fallback={<StudioSidebarSkeleton />}>
            <StudioShellSidebar />
          </Suspense>
        </Box>
        <StudioAnimatedOutlet />
      </AxAppShell>
    </RbacGuard>
  );
}

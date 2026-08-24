/**
 * 模块：src/apps/web-admin/src/layout/modules/city/CityShellLayout.tsx
 * 作用：租户/城市演示壳 — 接入统一五域 AxAppShell
 * 怎么用：layout/modules/city/registry 登记；路由 layoutId=city
 * 解决：去掉顶栏堆砌；城市页走制造全景域
 * 上游：AxAppShell
 * 下游：pages/city-home · pulse · hub · workbench
 * 关联：plan Step2 · V-03
 */
import { Outlet } from "react-router-dom";
import { AxAppShell } from "@/components/ax-shell";

/**
 * 功能：城市域壳。
 * 业务含义：制造全景/运营/资产/工作台共用五域 chrome。
 * 上游：router layoutId=city。
 * 下游：Outlet。
 */
export function CityShellLayout() {
  // 业务：不再等 catalog 才出壳；导航必须立刻可见
  return (
    <AxAppShell>
      <Outlet />
    </AxAppShell>
  );
}

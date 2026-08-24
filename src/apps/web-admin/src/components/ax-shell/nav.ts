/**
 * 模块：src/apps/web-admin/src/components/ax-shell/nav.ts
 * 作用：五域导航真源（路径 · 标签 · 是否当前）
 * 怎么用：AxAppShell 侧栏 map AX_NAV
 * 解决：city/studio/platform 共用同一信息架构，禁止三套壳各写一套链
 * 上游：plan Step2 · V-03
 * 下游：AxAppShell
 * 关联：materials 五域：全景/连接/资产/运营/治理
 */

export type AxNavItem = {
  /** 落地路径 */
  to: string;
  /** 侧栏文案 */
  label: string;
  /** 当前路径是否高亮本域 */
  match: (pathname: string) => boolean;
};

/** 工作台不进五域，从制造全景进入。 */
export const AX_NAV: readonly AxNavItem[] = [
  {
    to: "/city",
    label: "制造全景",
    match: (p) =>
      p === "/city" || p.startsWith("/city/home") || p.startsWith("/city/workbench"),
  },
  {
    to: "/studio/connect",
    label: "产业连接",
    match: (p) => p.startsWith("/studio"),
  },
  {
    to: "/city/hub",
    label: "资产与复制",
    match: (p) => p.startsWith("/city/hub"),
  },
  {
    to: "/city/pulse",
    label: "运营与合规",
    match: (p) => p.startsWith("/city/pulse"),
  },
  {
    to: "/platform/tenants",
    label: "平台治理",
    match: (p) => p.startsWith("/platform"),
  },
];

/**
 * 功能：按路径取顶栏标题。
 * 业务含义：用户始终知道自己在哪一域。
 * 上游：AxAppShell。
 * 下游：顶栏 Typography。
 */
export function axShellTitle(pathname: string): string {
  // 业务：工作台挂在制造全景下，顶栏单独标「职能工作台」
  if (pathname.startsWith("/city/workbench")) return "职能工作台";
  const hit = AX_NAV.find((item) => item.match(pathname));
  return hit?.label ?? "Ax OS";
}

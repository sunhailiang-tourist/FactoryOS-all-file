/**
 * 模块：src/apps/web-admin/src/api/functions/city-home/catalog.fn.ts
 * 作用：拉取 MVP 城市演示目录（租户/系统/运营/资产/AI）
 * 怎么用：仅经 useMvpCityCatalog；禁止 pages 直引
 * 解决：M-08 首页数据唯一真源走 HTTP+MSW
 * 上游：GET /v1/mvp-city/catalog · handlers/mvp-city
 * 下游：api/query/hooks/useMvpCityCatalog
 * 关联：plan Step2 · M-08
 */
import { http } from "@/api/request";
import type { MvpCityCatalog } from "@/mocks/mvp-city";

/**
 * 功能：GET MVP 城市 catalog。
 * 业务含义：城市首页四象限与顶栏租户上下文的 Server State 真源。
 * 上游：useMvpCityCatalog。
 * 下游：api/request · MSW handlers/mvp-city。
 */
export async function getMvpCityCatalog(): Promise<MvpCityCatalog> {
  // 业务：一次拉全目录，页面按当前租户切片展示
  return http.get<MvpCityCatalog>("/v1/mvp-city/catalog");
}

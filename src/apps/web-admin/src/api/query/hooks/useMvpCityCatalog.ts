/**
 * 模块：src/apps/web-admin/src/api/query/hooks/useMvpCityCatalog.ts
 * 作用：MVP 城市 catalog Server State hook
 * 怎么用：pages/layout import { useMvpCityCatalog } from '@/api/query/hooks/useMvpCityCatalog'
 * 解决：pages 禁直引 api/functions；假数据经 MSW 唯一真源
 * 上游：getMvpCityCatalog · mvpCityKeys
 * 下游：CityHomePage · CityShellLayout
 * 关联：plan Step2 · M-08 · W-02
 */
import { useQuery } from "@tanstack/react-query";
import { getMvpCityCatalog } from "@/api/functions/city-home/catalog.fn";
import { mvpCityKeys } from "@/api/query/keys";

/**
 * 功能：订阅 MVP 城市目录。
 * 业务含义：城市首页与壳层读取租户/系统/脉搏/资产/AI 脚本。
 * 上游：CityHomePage · CityShellLayout。
 * 下游：getMvpCityCatalog。
 */
export function useMvpCityCatalog() {
  // 业务：统一 loading/error/data；端点 GET /v1/mvp-city/catalog（MSW）
  return useQuery({
    queryKey: mvpCityKeys.catalog(),
    queryFn: getMvpCityCatalog,
  });
}

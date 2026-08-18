/**
 * 模块：src/apps/web-admin/src/api/query/hooks/useMvpCityCatalog.test.tsx
 * 作用：Step2 · mvp-city catalog Query+MSW（先红）
 * 怎么用：pnpm vitest run src/api/query/hooks/useMvpCityCatalog.test.tsx
 * 解决：pages 走 query；假数据唯一真源
 * 上游：GET /v1/mvp-city/catalog · handlers/mvp-city
 * 下游：CityHomePage
 * 关联：M-08 · W-02/W-04
 *
 * 落盘说明：复制到 src/api/query/hooks/useMvpCityCatalog.test.tsx（须 code.ok）
 */
import { QueryClientProvider } from "@tanstack/react-query";
import { renderHook, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, it } from "vitest";
import { createQueryClient } from "@/api/query/client";
import { useMvpCityCatalog } from "./useMvpCityCatalog";

function wrapper({ children }: { children: ReactNode }) {
  const client = createQueryClient();
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}

describe("useMvpCityCatalog · M-08", () => {
  it("T2-06 · 从 MSW 拉到双系统与五系统租户", async () => {
    const { result } = renderHook(() => useMvpCityCatalog(), { wrapper });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    const tenants = result.current.data?.tenants ?? [];
    expect(tenants.map((t) => t.id)).toEqual(
      expect.arrayContaining(["tenant-duo-dingtalk-kingdee", "tenant-multi-five"]),
    );
    expect(result.current.data?.systems?.length).toBeGreaterThanOrEqual(2);
  });
});

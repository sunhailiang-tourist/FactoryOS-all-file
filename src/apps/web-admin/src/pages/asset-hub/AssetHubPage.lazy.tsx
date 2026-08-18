/**
 * 模块：src/apps/web-admin/src/pages/asset-hub/AssetHubPage.lazy.tsx
 * 作用：资产中枢 — 包列表 / 内容摘要 / 复用到新租户三步向导
 * 怎么用：router asset.hub · layoutId=city · /city/hub
 * 解决：M-02 沉淀复用演示；M-07 AiCoach；无真 Package 下载
 * 上游：useMvpCityCatalog · AiCoach
 * 下游：向导本地 state
 * 关联：plan Step6 · pages/asset-hub/contracts/README.md
 */
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import CircularProgress from "@mui/material/CircularProgress";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useState } from "react";
import { useMvpCityCatalog } from "@/api/query/hooks/useMvpCityCatalog";
import { AiCoach } from "@/components/ai-coach";

type WizardStep = "pick" | "diff" | "done";

const TARGET_TENANT_ID = "tenant-multi-five";

/**
 * 功能：资产中枢页。
 * 业务含义：查看沉淀资产包并演示复用到目标租户（Mock 三步）。
 * 上游：router asset.hub。
 * 下游：AiCoach（演示态无跳转）。
 */
export default function AssetHubPage() {
  // 业务：包与租户唯一真源 catalog；禁止内联租户字面量
  const { data: catalog, isLoading, isError } = useMvpCityCatalog();
  const [summaryPackId, setSummaryPackId] = useState<string | null>(null);
  const [wizardPackId, setWizardPackId] = useState<string | null>(null);
  const [wizardStep, setWizardStep] = useState<WizardStep>("pick");

  if (isLoading) {
    return (
      <Box display="flex" justifyContent="center" p={4}>
        <CircularProgress aria-label="加载资产中枢" />
      </Box>
    );
  }

  if (isError || !catalog) {
    return (
      <Typography color="error" role="alert">
        资产目录加载失败
      </Typography>
    );
  }

  const script = catalog.aiScripts.find((s) => s.nodeId === "asset-hub");
  const tenantName = (id: string) =>
    catalog.tenants.find((t) => t.id === id)?.name ?? id;
  const targetTenant = catalog.tenants.find((t) => t.id === TARGET_TENANT_ID);
  const summaryPack = catalog.assets.find((a) => a.id === summaryPackId);
  const wizardPack = catalog.assets.find((a) => a.id === wizardPackId);

  const openWizard = (packId: string) => {
    setWizardPackId(packId);
    setWizardStep("pick");
  };

  const closeWizard = () => {
    setWizardPackId(null);
    setWizardStep("pick");
  };

  return (
    <Stack spacing={2}>
      <Typography variant="h5">资产中枢</Typography>

      {script ? (
        <AiCoach
          nodeId="asset-hub"
          narration={script.narration}
          suggestion={script.suggestion}
        />
      ) : null}

      <Stack spacing={1.5}>
        {catalog.assets.map((pack) => (
          <Box
            key={pack.id}
            component="article"
            role="article"
            aria-label={pack.name}
            p={2}
            border={1}
            borderColor="divider"
            borderRadius={1}
          >
            <Typography variant="subtitle1" fontWeight={600}>
              {pack.name}
            </Typography>
            <Typography variant="body2">版本 {pack.version}</Typography>
            <Typography variant="body2">
              含系统 {pack.systems.join(" · ")}
            </Typography>
            <Typography variant="body2" color="text.secondary" component="div">
              来源
              <Typography component="span" variant="body2" display="block">
                {tenantName(pack.sourceTenantId)}
              </Typography>
            </Typography>
            <Box display="flex" gap={1} mt={1} flexWrap="wrap">
              <Button
                size="small"
                variant="outlined"
                onClick={() => setSummaryPackId(pack.id)}
              >
                查看摘要
              </Button>
              <Button
                size="small"
                variant="contained"
                onClick={() => openWizard(pack.id)}
              >
                复用到新租户
              </Button>
            </Box>
          </Box>
        ))}
      </Stack>

      {summaryPack ? (
        <Box
          component="section"
          role="region"
          aria-label="内容摘要"
          p={2}
          border={1}
          borderColor="divider"
          borderRadius={1}
        >
          <Typography variant="subtitle1" gutterBottom>
            内容摘要 · {summaryPack.name}
          </Typography>
          <Typography variant="body2">
            包内系统：{summaryPack.systems.join(" · ")}
          </Typography>
        </Box>
      ) : null}

      {wizardPack ? (
        <Box
          component="section"
          role="region"
          aria-label="复用向导"
          p={2}
          border={1}
          borderColor="primary.light"
          borderRadius={1}
        >
          <Typography variant="subtitle1" gutterBottom>
            复用向导
          </Typography>
          {wizardStep === "pick" ? (
            <>
              <Typography variant="body2">选包：{wizardPack.name}</Typography>
              <Box display="flex" gap={1} mt={1}>
                <Button size="small" variant="contained" onClick={() => setWizardStep("diff")}>
                  下一步
                </Button>
                <Button size="small" onClick={closeWizard}>
                  取消
                </Button>
              </Box>
            </>
          ) : null}
          {wizardStep === "diff" ? (
            <>
              <Typography variant="body2">差量确认</Typography>
              <Typography variant="body2">目标租户</Typography>
              <Typography variant="body2">
                {targetTenant?.name ?? TARGET_TENANT_ID}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                将把 {wizardPack.name} 复用到上述租户（演示态，无真导入）
              </Typography>
              <Box display="flex" gap={1} mt={1}>
                <Button size="small" variant="contained" onClick={() => setWizardStep("done")}>
                  确认
                </Button>
                <Button size="small" onClick={() => setWizardStep("pick")}>
                  上一步
                </Button>
              </Box>
            </>
          ) : null}
          {wizardStep === "done" ? (
            <>
              <Typography variant="body2" color="success.main">
                完成：已模拟复用 {wizardPack.name}
              </Typography>
              <Button size="small" sx={{ mt: 1 }} onClick={closeWizard}>
                关闭
              </Button>
            </>
          ) : null}
        </Box>
      ) : null}
    </Stack>
  );
}

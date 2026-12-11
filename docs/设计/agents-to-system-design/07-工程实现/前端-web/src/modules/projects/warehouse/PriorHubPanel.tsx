/**
 * 资料仓库 · 先验资料库枢纽（子 Tab）。
 *
 * 作用：网络材料 / 规则文档 /（封存）Browser-use / 补充资料 同属观察面。
 * 上游：WarehousePage 主 Tab「先验资料库」。
 * 下游：PriorLibraryPanel · BrowserUseObservePanel · SideDocsPanel；禁止改资料台。
 * 关联文档：FD-BU-UPSTREAM-v1.0.2 §10.1（Tab 序钉死；封存时隐藏 Browser-use）。
 */
import { useState } from "react";
import { Box, Tab, Tabs } from "@mui/material";
import { BROWSER_USE_SEALED } from "../browserUseSeal";
import BrowserUseObservePanel from "./BrowserUseObservePanel";
import PriorLibraryPanel from "./PriorLibraryPanel";
import SideDocsPanel from "./SideDocsPanel";

export default function PriorHubPanel(props: { projectId: string }) {
  const { projectId } = props;
  const [sub, setSub] = useState(0);

  // 封存：三 Tab（网络材料 / 规则文档 / 补充资料）；解封后恢复第四 Tab Browser-use
  if (BROWSER_USE_SEALED) {
    return (
      <Box>
        <Tabs
          value={sub}
          onChange={(_, v: number) => setSub(v)}
          variant="scrollable"
          scrollButtons="auto"
          sx={{ borderBottom: 1, borderColor: "divider", mb: 2, minHeight: 44 }}
        >
          <Tab label="网络材料" />
          <Tab label="规则文档" />
          <Tab label="补充资料" />
        </Tabs>
        {sub === 0 ? <PriorLibraryPanel projectId={projectId} /> : null}
        {sub === 1 ? <SideDocsPanel projectId={projectId} kind="rules" /> : null}
        {sub === 2 ? <SideDocsPanel projectId={projectId} kind="supplement" /> : null}
      </Box>
    );
  }

  return (
    <Box>
      <Tabs
        value={sub}
        onChange={(_, v: number) => setSub(v)}
        variant="scrollable"
        scrollButtons="auto"
        sx={{ borderBottom: 1, borderColor: "divider", mb: 2, minHeight: 44 }}
      >
        <Tab label="网络材料" />
        <Tab label="规则文档" />
        <Tab label="Browser-use" />
        <Tab label="补充资料" />
      </Tabs>
      {sub === 0 ? <PriorLibraryPanel projectId={projectId} /> : null}
      {sub === 1 ? <SideDocsPanel projectId={projectId} kind="rules" /> : null}
      {sub === 2 ? <BrowserUseObservePanel projectId={projectId} /> : null}
      {sub === 3 ? <SideDocsPanel projectId={projectId} kind="supplement" /> : null}
    </Box>
  );
}

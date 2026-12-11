/**
 * 资料仓库 · SQL识库枢纽（三子 Tab）。
 *
 * 作用：全量功能抓取 / SOP功能预核 / 完整sql结构。
 * 上游：WarehousePage「SQL识库」。
 * 下游：SqlRecognitionPanel · SopPrecheckPanel · SqlSchemaPanel；禁止改地图/资料台。
 */
import { useState } from "react";
import { Box, Tab, Tabs } from "@mui/material";
import SqlRecognitionPanel from "./SqlRecognitionPanel";
import SopPrecheckPanel from "./SopPrecheckPanel";
import SqlSchemaPanel from "./SqlSchemaPanel";

export default function SqlHubPanel(props: { projectId: string }) {
  const { projectId } = props;
  const [sub, setSub] = useState(0);

  return (
    <Box>
      <Tabs
        value={sub}
        onChange={(_, v: number) => setSub(v)}
        variant="scrollable"
        scrollButtons="auto"
        sx={{ borderBottom: 1, borderColor: "divider", mb: 2, minHeight: 44 }}
      >
        <Tab label="全量功能抓取" />
        <Tab label="SOP功能预核" />
        <Tab label="完整sql结构" />
      </Tabs>
      {sub === 0 ? <SqlRecognitionPanel projectId={projectId} /> : null}
      {sub === 1 ? <SopPrecheckPanel projectId={projectId} /> : null}
      {sub === 2 ? <SqlSchemaPanel projectId={projectId} /> : null}
    </Box>
  );
}

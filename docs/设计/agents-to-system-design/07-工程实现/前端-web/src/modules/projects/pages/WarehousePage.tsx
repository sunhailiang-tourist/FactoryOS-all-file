/**
 * 资料仓库 · 基础界面壳。
 *
 * 作用：槽位一览 + 顶层三 Tab；先验资料库内再分网络材料/规则/补充。
 * 上游：项目列表 / 功能地图 RouterLink。
 * 下游：warehouse/* 只读；禁止 discover / L1 / prior 写接口。
 */
import { useMemo, useState } from "react";
import {
  Alert,
  Box,
  Button,
  Chip,
  Paper,
  Tab,
  Tabs,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Typography,
} from "@mui/material";
import { Link as RouterLink, useParams } from "react-router-dom";
import PageFrame from "../../../platform/PageFrame";
import PriorHubPanel from "../warehouse/PriorHubPanel";
import SqlHubPanel from "../warehouse/SqlHubPanel";
import WarehouseDownloadFab from "../warehouse/WarehouseDownloadFab";
import { WAREHOUSE_SECTIONS } from "../warehouse/sectionPanels";
import { WAREHOUSE_SLOTS } from "../warehouse/slotCatalog";

export default function WarehousePage() {
  const { id } = useParams();
  const [tab, setTab] = useState(0);
  const active = useMemo(
    () => WAREHOUSE_SECTIONS[tab] ?? WAREHOUSE_SECTIONS[0],
    [tab],
  );

  return (
    <PageFrame
      fullWidth
      title="资料仓库"
      subtitle="项目已梳理/已分析资料的观察入口。先验资料库含网络材料/规则/补充；不替代功能地图、先验资料台。"
    >
      <Box sx={{ mb: 2 }}>
        <Button
          variant="contained"
          component={RouterLink}
          to={`/projects/${id}/map`}
          sx={{ minWidth: 120 }}
        >
          返回
        </Button>
      </Box>

      <Alert severity="info" sx={{ mb: 2 }}>
        <Typography variant="body2" component="div">
          <strong>意图（当前阶段）</strong>
          <Box component="ul" sx={{ m: 0, pl: 2.5 }}>
            <li>总仓与生产者解耦：抓取 / 预核 / 资料台各自产出，仓只观察与统一只读。</li>
            <li>规则文档、补充资料隶属先验资料库（子 Tab）；Browser-use 整段已封存下线（代码保留，Tab 隐藏）。</li>
            <li>Agent 后置；本页不触发目标库 Job，不改其他功能状态。</li>
          </Box>
        </Typography>
      </Alert>

      <Typography variant="h6" sx={{ mb: 1 }}>
        槽位一览（设计中 · 尚未接线）
      </Typography>
      <Table size="small" sx={{ mb: 4 }}>
        <TableHead>
          <TableRow>
            <TableCell>槽位</TableCell>
            <TableCell>是什么</TableCell>
            <TableCell>能力上限</TableCell>
            <TableCell width={120}>状态</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {WAREHOUSE_SLOTS.map((s) => (
            <TableRow key={s.id}>
              <TableCell sx={{ fontWeight: 800, whiteSpace: "nowrap" }}>{s.label}</TableCell>
              <TableCell>{s.summary}</TableCell>
              <TableCell>
                <Typography variant="body2" color="text.secondary">
                  {s.ceiling}
                </Typography>
              </TableCell>
              <TableCell>
                <Chip size="small" color="default" label="待设计" />
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>

      <Typography variant="h6" sx={{ mb: 1 }}>
        仓面分区
      </Typography>
      <Tabs
        value={tab}
        onChange={(_, v: number) => setTab(v)}
        variant="scrollable"
        scrollButtons="auto"
        sx={{
          borderBottom: 1,
          borderColor: "divider",
          mb: 0,
          minHeight: 52,
        }}
      >
        {WAREHOUSE_SECTIONS.map((sec) => (
          <Tab key={sec.id} label={sec.title} id={`warehouse-tab-${sec.id}`} />
        ))}
      </Tabs>

      <Paper
        variant="outlined"
        sx={{ p: 2.5, borderTopLeftRadius: 0, borderTopRightRadius: 0 }}
        role="tabpanel"
        aria-labelledby={`warehouse-tab-${active.id}`}
      >
        {active.id === "prior_library" && id ? (
          <PriorHubPanel projectId={id} />
        ) : active.id === "sql_menu_catalog" && id ? (
          <SqlHubPanel projectId={id} />
        ) : (
          <>
            <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: 1, flexWrap: "wrap" }}>
              <Typography variant="subtitle1" fontWeight={800}>
                {active.title}
              </Typography>
              <Chip size="small" label="壳 · 未接线" />
            </Box>
            <Typography variant="body2" sx={{ mb: 0.5 }}>
              {active.summary}
            </Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
              上限：{active.ceiling}
            </Typography>
            <Alert severity="warning" variant="outlined">
              {active.emptyHint}
            </Alert>
          </>
        )}
      </Paper>

      {id ? <WarehouseDownloadFab projectId={id} /> : null}
    </PageFrame>
  );
}

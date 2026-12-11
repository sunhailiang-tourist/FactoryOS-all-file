import { useEffect, useState } from "react";
import { Table, TableBody, TableCell, TableHead, TableRow } from "@mui/material";
import PageFrame from "../../../platform/PageFrame";
import { getJson } from "../../../platform/apiClient";

export default function PoolPage() {
  const [rows, setRows] = useState<
    { capability_id: string; version: string; mcp_path: string; published_at: string }[]
  >([]);

  useEffect(() => {
    getJson<typeof rows>("/api/v1/pool").then((e) => {
      if (e.code === "ARW_OK") setRows(e.data || []);
    });
  }, []);

  return (
    <PageFrame title="功能池" subtitle="已发布不可变版本 + MCP 路径">
      <Table size="small">
        <TableHead>
          <TableRow>
            <TableCell>能力</TableCell>
            <TableCell>版本</TableCell>
            <TableCell>发布时间</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {rows.map((r) => (
            <TableRow key={`${r.capability_id}:${r.version}`}>
              <TableCell>{r.capability_id}</TableCell>
              <TableCell>{r.version}</TableCell>
              <TableCell>{r.published_at}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </PageFrame>
  );
}

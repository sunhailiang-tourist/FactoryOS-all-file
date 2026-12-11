import { useEffect, useState } from "react";
import { Table, TableBody, TableCell, TableHead, TableRow } from "@mui/material";
import PageFrame from "../../../platform/PageFrame";
import { getJson } from "../../../platform/apiClient";

export default function AgentsPage() {
  const [rows, setRows] = useState<{ agent_id: string; kind: string; status: string }[]>([]);
  useEffect(() => {
    getJson<typeof rows>("/api/v1/agents").then((e) => {
      if (e.code === "ARW_OK") setRows(e.data || []);
    });
  }, []);
  return (
    <PageFrame title="Agents" subtitle="Coding Agent 登记（默认 cursor 模式 A）">
      <Table size="small">
        <TableHead>
          <TableRow>
            <TableCell>ID</TableCell>
            <TableCell>Kind</TableCell>
            <TableCell>Status</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {rows.map((r) => (
            <TableRow key={r.agent_id}>
              <TableCell>{r.agent_id}</TableCell>
              <TableCell>{r.kind}</TableCell>
              <TableCell>{r.status}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </PageFrame>
  );
}

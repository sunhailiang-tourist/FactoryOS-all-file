import { useEffect, useState } from "react";
import { Button, Stack, Table, TableBody, TableCell, TableHead, TableRow, Typography } from "@mui/material";
import { Link as RouterLink } from "react-router-dom";
import PageFrame from "../../../platform/PageFrame";
import { getJson, postJson } from "../../../platform/apiClient";

type Target = { id: string; label: string; env: string; authorization_id: string };

export default function TargetsPage() {
  const [rows, setRows] = useState<Target[]>([]);
  const [msg, setMsg] = useState("");

  const reload = () =>
    getJson<Target[]>("/api/v1/targets").then((e) => {
      if (e.code === "ARW_OK") setRows(e.data || []);
    });

  useEffect(() => {
    reload();
  }, []);

  return (
    <PageFrame title="目标系统" subtitle="IT：登记 Target 并只读探测（GWT#4）。">
      <Stack direction="row" spacing={1} sx={{ mb: 2 }}>
        <Button component={RouterLink} to="/wizard/new-target" variant="contained">
          新建向导
        </Button>
        <Button onClick={() => reload()}>刷新</Button>
      </Stack>
      {msg ? <Typography color="text.secondary">{msg}</Typography> : null}
      <Table size="small">
        <TableHead>
          <TableRow>
            <TableCell>标签</TableCell>
            <TableCell>环境</TableCell>
            <TableCell>操作</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {rows.map((t) => (
            <TableRow key={t.id}>
              <TableCell>{t.label}</TableCell>
              <TableCell>{t.env}</TableCell>
              <TableCell>
                <Button
                  size="small"
                  onClick={async () => {
                    const r = await postJson<{ reachable: boolean; latency_ms: number }>(
                      `/api/v1/targets/${t.id}/probe`,
                      {},
                    );
                    setMsg(`${r.code}: ${JSON.stringify(r.data)}`);
                  }}
                >
                  探测
                </Button>
                <Button size="small" component={RouterLink} to={`/targets/${t.id}/evidence`}>
                  证据
                </Button>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </PageFrame>
  );
}

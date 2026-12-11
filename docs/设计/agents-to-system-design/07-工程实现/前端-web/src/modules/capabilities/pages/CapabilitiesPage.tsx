import { useEffect, useState } from "react";
import { Button, Stack, Table, TableBody, TableCell, TableHead, TableRow, Alert } from "@mui/material";
import { Link as RouterLink } from "react-router-dom";
import PageFrame from "../../../platform/PageFrame";
import { getJson, postJson } from "../../../platform/apiClient";

export default function CapabilitiesPage() {
  const [rows, setRows] = useState<{ id: string; status: string; fidelity: string; version: string }[]>([]);
  const [msg, setMsg] = useState("");

  const reload = () =>
    getJson<typeof rows>("/api/v1/capabilities").then((e) => {
      if (e.code === "ARW_OK") setRows(e.data || []);
    });

  useEffect(() => {
    reload();
  }, []);

  return (
    <PageFrame title="能力" subtitle="从 DOMAIN_TEMPLATE 预填并校验 Schema。">
      <Stack direction="row" spacing={1} sx={{ mb: 2 }}>
        <Button
          variant="contained"
          onClick={async () => {
            const t = await getJson<Record<string, unknown>>(
              "/api/v1/capabilities/templates/sales_lookup_deal_price",
            );
            if (t.code !== "ARW_OK") {
              setMsg(t.code);
              return;
            }
            const doc = { ...t.data, capability_id: `sales.lookup_deal_price_${Date.now()}` };
            const r = await postJson("/api/v1/capabilities", doc);
            setMsg(r.code);
            reload();
          }}
        >
          从模板创建成交价能力
        </Button>
        <Button onClick={() => reload()}>刷新</Button>
      </Stack>
      {msg ? <Alert severity="info">{msg}</Alert> : null}
      <Table size="small">
        <TableHead>
          <TableRow>
            <TableCell>ID</TableCell>
            <TableCell>状态</TableCell>
            <TableCell>保真</TableCell>
            <TableCell />
          </TableRow>
        </TableHead>
        <TableBody>
          {rows.map((r) => (
            <TableRow key={r.id}>
              <TableCell>{r.id}</TableCell>
              <TableCell>{r.status}</TableCell>
              <TableCell>{r.fidelity}</TableCell>
              <TableCell>
                <Button size="small" component={RouterLink} to={`/capabilities/${encodeURIComponent(r.id)}/review`}>
                  审批
                </Button>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </PageFrame>
  );
}

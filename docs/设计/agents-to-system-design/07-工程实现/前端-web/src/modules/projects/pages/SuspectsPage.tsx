/**
 * 存疑队列：只处理机器没把握的节点。
 */
import { useEffect, useState } from "react";
import { Alert, Button, Stack, Table, TableBody, TableCell, TableHead, TableRow } from "@mui/material";
import { Link as RouterLink, useParams } from "react-router-dom";
import PageFrame from "../../../platform/PageFrame";
import { getJson, patchJson } from "../../../platform/apiClient";

type Node = {
  id: string;
  name: string;
  path: string;
  confuse_with: string;
  status: string;
};

export default function SuspectsPage() {
  const { id } = useParams();
  const [rows, setRows] = useState<Node[]>([]);
  const [msg, setMsg] = useState("");

  const load = async () => {
    const r = await getJson<Node[]>(`/api/v1/projects/${id}/suspects`);
    if (r.code !== "ARW_OK") {
      setMsg(`${r.code}: ${r.message}`);
      return;
    }
    setRows(r.data || []);
  };

  useEffect(() => {
    void load();
  }, [id]);

  return (
    <PageFrame title="存疑队列" subtitle="确认 / 驳回后才允许签发整张地图。">
      <Stack direction="row" spacing={2} sx={{ mb: 2 }}>
        <Button component={RouterLink} to={`/projects/${id}/map`}>
          回功能地图
        </Button>
        <Button onClick={() => void load()}>刷新</Button>
      </Stack>
      {msg ? <Alert sx={{ mb: 2 }}>{msg}</Alert> : null}
      <Table size="small">
        <TableHead>
          <TableRow>
            <TableCell>名称</TableCell>
            <TableCell>路径</TableCell>
            <TableCell>易混提示</TableCell>
            <TableCell>裁定</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {rows.map((n) => (
            <TableRow key={n.id}>
              <TableCell>{n.name}</TableCell>
              <TableCell>{n.path}</TableCell>
              <TableCell>{n.confuse_with}</TableCell>
              <TableCell>
                <Button
                  size="small"
                  onClick={async () => {
                    const r = await patchJson(`/api/v1/projects/${id}/map/nodes/${n.id}`, {
                      status: "draft",
                      closed_loop: true,
                    });
                    setMsg(`${r.code}: 标为可编辑草案`);
                    await load();
                  }}
                >
                  转草案
                </Button>
                <Button
                  size="small"
                  color="warning"
                  onClick={async () => {
                    const r = await patchJson(`/api/v1/projects/${id}/map/nodes/${n.id}`, {
                      status: "rejected",
                    });
                    setMsg(`${r.code}: 已驳回`);
                    await load();
                  }}
                >
                  驳回不拆
                </Button>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
      {!rows.length ? <Alert severity="success">无存疑节点</Alert> : null}
    </PageFrame>
  );
}

/**
 * 项目列表。
 * 作用：产品 V1 入口；进入地图 / 新建 / 删除垃圾数据。
 */
import { useEffect, useState } from "react";
import { Alert, Button, Chip, Stack, Table, TableBody, TableCell, TableHead, TableRow } from "@mui/material";
import { Link as RouterLink } from "react-router-dom";
import PageFrame from "../../../platform/PageFrame";
import { deleteJson, getJson, postJson } from "../../../platform/apiClient";

type Project = {
  id: string;
  name: string;
  system_label: string;
  map_status: string;
  probe_ok: boolean;
};

export default function ProjectsPage() {
  const [rows, setRows] = useState<Project[]>([]);
  const [err, setErr] = useState("");
  const [info, setInfo] = useState("");

  const load = async () => {
    const r = await getJson<Project[]>("/api/v1/projects");
    if (r.code !== "ARW_OK") {
      setErr(`${r.code}: ${r.message}`);
      return;
    }
    setErr("");
    setRows(r.data || []);
  };

  useEffect(() => {
    void load();
  }, []);

  return (
    <PageFrame title="项目" subtitle="双验通锁定目标 → 功能地图 HITL → 按叶开拆。">
      <Stack direction="row" spacing={2} sx={{ mb: 2, flexWrap: "wrap" }}>
        <Button variant="contained" component={RouterLink} to="/projects/new">
          新建项目
        </Button>
        <Button onClick={() => void load()}>刷新</Button>
        <Button
          color="warning"
          onClick={async () => {
            const r = await postJson<{ deleted_count: number }>("/api/v1/projects/purge-unready", {});
            if (r.code !== "ARW_OK") {
              setErr(`${r.code}: ${r.message}`);
              return;
            }
            setInfo(`已清理未就绪项目 ${r.data.deleted_count} 条`);
            await load();
          }}
        >
          清理未就绪
        </Button>
      </Stack>
      {err ? <Alert severity="error" sx={{ mb: 1 }}>{err}</Alert> : null}
      {info ? <Alert severity="success" sx={{ mb: 1 }}>{info}</Alert> : null}
      <Table>
        <TableHead>
          <TableRow>
            <TableCell>名称</TableCell>
            <TableCell>系统</TableCell>
            <TableCell>探测</TableCell>
            <TableCell>地图</TableCell>
            <TableCell>操作</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {rows.map((p) => (
            <TableRow key={p.id}>
              <TableCell sx={{ fontWeight: 800 }}>{p.name}</TableCell>
              <TableCell>{p.system_label}</TableCell>
              <TableCell>
                <Chip size="small" color={p.probe_ok ? "success" : "warning"} label={p.probe_ok ? "双绿" : "未就绪"} />
              </TableCell>
              <TableCell>{p.map_status}</TableCell>
              <TableCell>
                <Button component={RouterLink} to={`/projects/${p.id}/map`} disabled={!p.probe_ok}>
                  功能地图
                </Button>
                <Button
                  size="small"
                  component={RouterLink}
                  to={`/projects/${p.id}/prior`}
                  disabled={!p.probe_ok}
                >
                  先验资料台
                </Button>
                <Button
                  size="small"
                  component={RouterLink}
                  to={`/projects/${p.id}/warehouse`}
                  disabled={!p.probe_ok}
                >
                  资料仓库
                </Button>
                <Button size="small" component={RouterLink} to={`/projects/${p.id}/suspects`} disabled={!p.probe_ok}>
                  存疑
                </Button>
                <Button
                  size="small"
                  color="error"
                  onClick={async () => {
                    if (!window.confirm(`删除项目「${p.name}」？`)) return;
                    const r = await deleteJson(`/api/v1/projects/${p.id}`);
                    if (r.code !== "ARW_OK") {
                      setErr(`${r.code}: ${r.message}`);
                      return;
                    }
                    setInfo(`已删除 ${p.name}`);
                    await load();
                  }}
                >
                  删除
                </Button>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
      {!rows.length ? <Alert severity="info">暂无项目，请新建。</Alert> : null}
    </PageFrame>
  );
}

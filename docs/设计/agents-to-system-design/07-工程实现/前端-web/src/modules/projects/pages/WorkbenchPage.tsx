/**
 * 开拆观测窗：绑定真实 Job 阶段时间线。
 */
import { useEffect, useState } from "react";
import { Alert, Button, Chip, Stack, Typography } from "@mui/material";
import { Link as RouterLink, useParams, useSearchParams } from "react-router-dom";
import PageFrame from "../../../platform/PageFrame";
import { getJson } from "../../../platform/apiClient";

type Job = {
  id: string;
  type: string;
  status: string;
  error_code?: string;
  result?: {
    path?: string;
    verb?: string;
    timeline?: { stage: string; at: string; ok: boolean }[];
    confuse_with?: string;
    note?: string;
  };
};

export default function WorkbenchPage() {
  const { id } = useParams();
  const [sp] = useSearchParams();
  const jobId = sp.get("job") || "";
  const [job, setJob] = useState<Job | null>(null);
  const [msg, setMsg] = useState("");

  const load = async () => {
    if (!jobId) {
      setMsg("缺少 job 查询参数");
      return;
    }
    const r = await getJson<Job>(`/api/v1/projects/jobs/${jobId}`);
    if (r.code !== "ARW_OK") {
      setMsg(`${r.code}: ${r.message}`);
      return;
    }
    setJob(r.data);
  };

  useEffect(() => {
    void load();
  }, [jobId]);

  return (
    <PageFrame title="逆向工作台" subtitle="状态窗与 Job 同源；非装饰进度条。">
      <Stack spacing={2} sx={{ maxWidth: 640 }}>
        <Stack direction="row" spacing={1}>
          <Button component={RouterLink} to={`/projects/${id}/map`}>
            回地图
          </Button>
          <Button onClick={() => void load()}>刷新 Job</Button>
        </Stack>
        {msg ? <Alert severity="warning">{msg}</Alert> : null}
        {job ? (
          <>
            <Typography>
              Job <code>{job.id}</code>
            </Typography>
            <Chip
              label={job.status}
              color={job.status === "succeeded" ? "success" : job.status === "failed" ? "error" : "default"}
            />
            {job.error_code ? <Alert severity="error">{job.error_code}</Alert> : null}
            <Typography variant="body2">能力路径：{job.result?.path}</Typography>
            <Typography variant="body2">动词：{job.result?.verb}</Typography>
            <Typography variant="body2">易混：{job.result?.confuse_with}</Typography>
            <Typography variant="subtitle2">阶段时间线</Typography>
            <Stack spacing={1}>
              {(job.result?.timeline || []).map((t, i) => (
                <Alert key={`${t.stage}-${i}`} severity={t.ok ? "success" : "error"}>
                  {t.stage} · {t.at}
                </Alert>
              ))}
            </Stack>
            {job.result?.note ? (
              <Typography variant="caption" color="text.secondary">
                {job.result.note}
              </Typography>
            ) : null}
          </>
        ) : null}
      </Stack>
    </PageFrame>
  );
}

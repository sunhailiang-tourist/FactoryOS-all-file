import { useEffect, useState } from "react";
import { Alert, Button, Stack, TextField } from "@mui/material";
import { useParams } from "react-router-dom";
import PageFrame from "../../../platform/PageFrame";
import { getJson, postJson } from "../../../platform/apiClient";

export default function JobPage() {
  const { id } = useParams();
  const [jobId, setJobId] = useState(id || "");
  const [msg, setMsg] = useState("");

  useEffect(() => {
    if (id) setJobId(id);
  }, [id]);

  return (
    <PageFrame title="任务" subtitle="查询 Job / agent-complete（模式 A）">
      <Stack spacing={2} sx={{ maxWidth: 480 }}>
        <TextField label="job_id" value={jobId} onChange={(e) => setJobId(e.target.value)} fullWidth />
        <Button
          onClick={async () => {
            const r = await getJson(`/api/v1/jobs/${jobId}`);
            setMsg(JSON.stringify(r));
          }}
        >
          查询
        </Button>
        <Button
          variant="contained"
          onClick={async () => {
            const r = await postJson(`/api/v1/jobs/${jobId}/agent-complete`, {
              test_exit_code: 0,
            });
            setMsg(JSON.stringify(r));
          }}
        >
          agent-complete (exit 0)
        </Button>
        {msg ? <Alert severity="info">{msg}</Alert> : null}
      </Stack>
    </PageFrame>
  );
}

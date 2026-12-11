import { useState } from "react";
import { Alert, Button, Stack } from "@mui/material";
import { useParams } from "react-router-dom";
import PageFrame from "../../../platform/PageFrame";
import { postJson } from "../../../platform/apiClient";

export default function EvidencePage() {
  const { id } = useParams();
  const [msg, setMsg] = useState("");
  const [workItemId, setWorkItemId] = useState("");

  return (
    <PageFrame title="证据任务" subtitle={`Target ${id} · SchemaCrawler / REA（GWT#5）`}>
      <Stack spacing={2} sx={{ maxWidth: 520 }}>
        <Button
          variant="outlined"
          onClick={async () => {
            const w = await postJson<{ id: string }>("/api/v1/work-items", { target_id: id });
            if (w.code === "ARW_OK") setWorkItemId(w.data.id);
            setMsg(`${w.code} work_item=${w.data?.id}`);
          }}
        >
          创建 work_item
        </Button>
        <Button
          variant="contained"
          disabled={!workItemId}
          onClick={async () => {
            const r = await postJson("/api/v1/evidence/jobs", {
              target_id: id,
              adapter: "rea",
              work_item_id: workItemId,
            });
            setMsg(`REA ${r.code}: ${JSON.stringify(r.data)?.slice(0, 400)}`);
          }}
        >
          触发 REA 证据
        </Button>
        <Button
          variant="contained"
          disabled={!workItemId}
          onClick={async () => {
            const r = await postJson("/api/v1/evidence/jobs", {
              target_id: id,
              adapter: "schemacrawler",
              work_item_id: workItemId,
            });
            setMsg(`Schema ${r.code}: ${JSON.stringify(r.data)?.slice(0, 400)}`);
          }}
        >
          触发结构证据
        </Button>
        {msg ? <Alert severity="info">{msg}</Alert> : null}
      </Stack>
    </PageFrame>
  );
}

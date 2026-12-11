import { useState } from "react";
import { Alert, Button, Stack, TextField } from "@mui/material";
import { useParams } from "react-router-dom";
import PageFrame from "../../../platform/PageFrame";
import { postJson } from "../../../platform/apiClient";

export default function ReviewPage() {
  const { id } = useParams();
  const [workItemId, setWorkItemId] = useState("");
  const [msg, setMsg] = useState("");

  return (
    <PageFrame title="HITL 审批" subtitle={`能力 ${id} · 强制 snapshot 留痕`}>
      <Stack spacing={2} sx={{ maxWidth: 480 }}>
        <TextField
          label="work_item_id"
          value={workItemId}
          onChange={(e) => setWorkItemId(e.target.value)}
          fullWidth
        />
        <Button
          variant="contained"
          onClick={async () => {
            const r = await postJson("/api/v1/gates/capability_review/decide", {
              work_item_id: workItemId,
              decision: "approve",
              comment: "业务确认可编码",
              seen_evidence_ids: ["ui"],
              seen_risk_class: "R0_read",
            });
            setMsg(`${r.code}: ${r.message}`);
          }}
        >
          批准
        </Button>
        {msg ? <Alert severity="info">{msg}</Alert> : null}
      </Stack>
    </PageFrame>
  );
}

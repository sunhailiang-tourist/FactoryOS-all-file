import { useState } from "react";
import { Alert, Button, Stack, TextField } from "@mui/material";
import { useParams } from "react-router-dom";
import PageFrame from "../../../platform/PageFrame";
import { postJson } from "../../../platform/apiClient";

export default function VerifyPage() {
  const { suiteId } = useParams();
  const [workItemId, setWorkItemId] = useState("");
  const [msg, setMsg] = useState("");

  return (
    <PageFrame title="验收 Diff" subtitle={`套件 ${suiteId || "sales.lookup_deal_price"}`}>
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
            const r = await postJson("/api/v1/verify/runs", {
              work_item_id: workItemId,
              suite_id: suiteId || "sales.lookup_deal_price",
            });
            setMsg(JSON.stringify(r).slice(0, 800));
          }}
        >
          运行对照
        </Button>
        {msg ? <Alert severity="info">{msg}</Alert> : null}
      </Stack>
    </PageFrame>
  );
}

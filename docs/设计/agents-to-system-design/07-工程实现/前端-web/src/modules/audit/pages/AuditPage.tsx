import { useEffect, useState } from "react";
import { Alert, Button, Stack, TextField, Typography } from "@mui/material";
import PageFrame from "../../../platform/PageFrame";
import { getJson, postJson } from "../../../platform/apiClient";

export default function AuditPage() {
  const [events, setEvents] = useState<unknown[]>([]);
  const [workItemId, setWorkItemId] = useState("");
  const [msg, setMsg] = useState("");

  useEffect(() => {
    getJson<{ length?: number } & unknown>("/api/v1/audit/events").then((e) => {
      if (e.code === "ARW_OK") setEvents((e.data as unknown[]) || []);
    });
  }, []);

  return (
    <PageFrame title="审计" subtitle="事件列表与脱敏导出（未脱敏 → DESENSITIZE_REQUIRED）">
      <Typography variant="body2" sx={{ mb: 2 }}>
        事件数：{Array.isArray(events) ? events.length : 0}
      </Typography>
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
            const r = await postJson("/api/v1/audit/export", {
              work_item_id: workItemId,
              desensitize: true,
            });
            setMsg(JSON.stringify(r));
          }}
        >
          脱敏导出
        </Button>
        {msg ? <Alert severity="info">{msg}</Alert> : null}
      </Stack>
    </PageFrame>
  );
}

import { useState } from "react";
import { Alert, Button, Stack, TextField } from "@mui/material";
import PageFrame from "../../../platform/PageFrame";
import { postJson } from "../../../platform/apiClient";

export default function NewTargetPage() {
  const [evidenceUrl, setEvidenceUrl] = useState("file://local-auth");
  const [label, setLabel] = useState("AIS-readonly");
  const [msg, setMsg] = useState("");

  return (
    <PageFrame title="新建目标向导" subtitle="授权备案 → 创建 Target（API-MUST）。">
      <Stack spacing={2} sx={{ maxWidth: 480 }}>
        <TextField
          label="授权证据 URL"
          value={evidenceUrl}
          onChange={(e) => setEvidenceUrl(e.target.value)}
          fullWidth
        />
        <TextField label="Target 标签" value={label} onChange={(e) => setLabel(e.target.value)} fullWidth />
        <Button
          variant="contained"
          onClick={async () => {
            const until = new Date(Date.now() + 30 * 864e5).toISOString();
            const a = await postJson<{ id: string }>("/api/v1/authorizations", {
              type: "written_ro",
              evidence_url: evidenceUrl,
              valid_until: until,
            });
            if (a.code !== "ARW_OK") {
              setMsg(`${a.code}: ${a.message}`);
              return;
            }
            const t = await postJson("/api/v1/targets", {
              env: "sandbox",
              dsn_ref: "env:default",
              authorization_id: a.data.id,
              label,
            });
            setMsg(`${t.code}: ${JSON.stringify(t.data)}`);
          }}
        >
          提交授权并创建 Target
        </Button>
        {msg ? <Alert severity="info">{msg}</Alert> : null}
      </Stack>
    </PageFrame>
  );
}

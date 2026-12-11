import { useEffect, useState } from "react";
import { Alert, FormControlLabel, Switch } from "@mui/material";
import PageFrame from "../../../platform/PageFrame";
import { getJson, patchJson } from "../../../platform/apiClient";

export default function SodPage() {
  const [enabled, setEnabled] = useState(false);
  const [msg, setMsg] = useState("");

  useEffect(() => {
    getJson<{ enabled: boolean }>("/api/v1/settings/sod").then((e) => {
      if (e.code === "ARW_OK") setEnabled(!!e.data.enabled);
    });
  }, []);

  return (
    <PageFrame title="SoD" subtitle="Gate 人 ≠ 编码人；可关（产品 Must）">
      <FormControlLabel
        control={
          <Switch
            checked={enabled}
            onChange={async (_, v) => {
              const r = await patchJson<{ enabled: boolean }>("/api/v1/settings/sod", {
                enabled: v,
              });
              if (r.code === "ARW_OK") setEnabled(r.data.enabled);
              setMsg(r.code);
            }}
          />
        }
        label={enabled ? "已启用" : "已关闭"}
      />
      {msg ? <Alert severity="info">{msg}</Alert> : null}
    </PageFrame>
  );
}

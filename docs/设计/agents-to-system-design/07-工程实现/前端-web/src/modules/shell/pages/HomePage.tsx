import { useEffect, useState } from "react";
import { Alert, Button, Chip, Stack } from "@mui/material";
import { Link as RouterLink } from "react-router-dom";
import PageFrame from "../../../platform/PageFrame";
import { fetchHealth, isOk } from "../../../platform/apiClient";
import { ARW_STATUS_CODES } from "../../../generated/statusCodes";

export default function HomePage() {
  const [health, setHealth] = useState("检测中…");
  const [code, setCode] = useState("");

  useEffect(() => {
    fetchHealth()
      .then((env) => {
        setCode(env.code);
        setHealth(isOk(env.code) ? `API ${env.data.status}` : `异常 ${env.code}`);
      })
      .catch(() => setHealth("API 不可达（请启动后端 :8787）"));
  }, []);

  return (
    <PageFrame
      title="ARW 逆向工作台"
      subtitle="产品主路径：新建项目（双验通）→ 功能地图 HITL → 按叶开拆与观测。"
    >
      <Stack direction="row" spacing={1} sx={{ mb: 2 }}>
        <Chip label="S0–S8" size="small" />
        <Chip label="V1 项目地图" size="small" color="primary" />
        <Chip
          label={code || "…"}
          color={code === ARW_STATUS_CODES.ARW_OK ? "success" : "default"}
          size="small"
        />
      </Stack>
      <Alert severity={code === ARW_STATUS_CODES.ARW_OK ? "success" : "info"} sx={{ mb: 2 }}>
        {health}
      </Alert>
      <Stack direction="row" spacing={1}>
        <Button variant="contained" component={RouterLink} to="/projects/new">
          新建项目
        </Button>
        <Button component={RouterLink} to="/projects">
          项目列表
        </Button>
      </Stack>
    </PageFrame>
  );
}

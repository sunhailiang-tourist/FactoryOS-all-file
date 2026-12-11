/**
 * 统一页面框：标题 + 说明 + 子内容。
 */
import { Box, Typography } from "@mui/material";
import type { ReactNode } from "react";

export default function PageFrame(props: {
  title: string;
  subtitle?: string;
  children?: ReactNode;
  /** 全宽铺开（功能地图等）；默认 960 适合表单页 */
  fullWidth?: boolean;
}) {
  return (
    <Box
      sx={{
        px: { xs: 3, md: 4 },
        py: { xs: 3, md: 3.5 },
        width: "100%",
        maxWidth: props.fullWidth ? "100%" : 960,
        boxSizing: "border-box",
      }}
    >
      <Typography variant="h4" component="h1" sx={{ mb: 1 }}>
        {props.title}
      </Typography>
      {props.subtitle ? (
        <Typography
          variant="body1"
          color="text.secondary"
          sx={{ mb: 3, maxWidth: props.fullWidth ? "100%" : 1080, lineHeight: 1.7 }}
        >
          {props.subtitle}
        </Typography>
      ) : null}
      {props.children}
    </Box>
  );
}

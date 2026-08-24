/**
 * 模块：src/apps/web-admin/src/pages/auth-login/components/LoginFormCard.tsx
 * 作用：登录玻璃卡（Logo · 品牌 · 三字段 · 渐变登录钮）
 * 怎么用：AuthLoginPage 左侧 / 窄屏居中挂载
 * 解决：V-01 与 Make LoginFormCard 1:1（MUI sx，不用 Tailwind）
 * 上游：AuthLoginPage
 * 下游：onLogin(account)
 * 关联：plan Step1 · Make App.tsx LoginFormCard
 */
import ArrowForwardIcon from "@mui/icons-material/ArrowForward";
import BusinessOutlinedIcon from "@mui/icons-material/BusinessOutlined";
import LockOutlinedIcon from "@mui/icons-material/LockOutlined";
import PersonOutlineIcon from "@mui/icons-material/PersonOutline";
import VisibilityIcon from "@mui/icons-material/Visibility";
import VisibilityOffIcon from "@mui/icons-material/VisibilityOff";
import Box from "@mui/material/Box";
import IconButton from "@mui/material/IconButton";
import InputBase from "@mui/material/InputBase";
import Typography from "@mui/material/Typography";
import { useState, type FormEvent } from "react";
import { useT } from "@/i18n/core/useT";
import axLogo from "@/pages/auth-login/ax-os-logo.png";

const fieldSx = {
  height: 46,
  display: "flex",
  alignItems: "center",
  borderRadius: "8px",
  border: "1px solid #1c3555",
  bgcolor: "rgba(6,18,38,0.85)",
  px: 2,
  gap: 1.5,
  transition: "border-color 160ms ease, box-shadow 160ms ease",
  "&:focus-within": {
    borderColor: "#2a85e8",
    boxShadow: "0 0 0 2px rgba(42,133,232,0.15), 0 0 18px rgba(20,100,220,0.12)",
  },
} as const;

const iconSx = { fontSize: 17, color: "#445d7a", flexShrink: 0 } as const;

const inputSx = {
  flex: 1,
  color: "#fff",
  fontSize: "13.5px",
  letterSpacing: "0.04em",
  "& input": { p: 0, color: "#fff", "&::placeholder": { color: "#445d7a", opacity: 1 } },
} as const;

type LoginFormCardProps = {
  onLogin: (account: string, tenant: string) => void;
};

/**
 * 功能：登录表单卡。
 * 业务含义：企业账号/密码/租户 ID 进入 Ax OS；账号决定分端。
 * 上游：AuthLoginPage。
 * 下游：resolveLoginDestination。
 */
export function LoginFormCard({ onLogin }: LoginFormCardProps) {
  // 业务：三字段仅本地 state；提交把账号/租户交给页面做分端，不调 HTTP
  const { t } = useT("auth-login");
  const [account, setAccount] = useState("");
  const [password, setPassword] = useState("");
  const [tenant, setTenant] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    onLogin(account, tenant);
  };

  return (
    <Box
      sx={{
        width: "100%",
        borderRadius: "16px",
        px: "36px",
        py: "32px",
        display: "flex",
        flexDirection: "column",
        background: "linear-gradient(160deg, rgba(6,16,40,0.92) 0%, rgba(3,10,28,0.96) 100%)",
        border: "1px solid rgba(30,100,220,0.28)",
        boxShadow:
          "0 0 80px rgba(8,80,220,0.12), 0 0 0 1px rgba(80,160,255,0.04), inset 0 1px 0 rgba(100,180,255,0.07)",
      }}
    >
      <Box display="flex" flexDirection="column" alignItems="center" textAlign="center" mb="28px">
        <Box component="img" src={axLogo} alt="Ax OS logo" sx={{ height: 64, width: "auto", mb: 1.5, objectFit: "contain" }} />
        <Typography
          sx={{
            fontFamily: "'Exo 2', sans-serif",
            fontSize: 22,
            fontWeight: 700,
            color: "#fff",
            letterSpacing: "0.18em",
            lineHeight: 1,
            mb: 1.5,
          }}
        >
          {t("brand")}
        </Typography>
        <Typography
          component="h1"
          sx={{
            fontFamily: "'Noto Sans SC', sans-serif",
            fontSize: 28,
            fontWeight: 900,
            color: "#fff",
            lineHeight: 1.2,
            mb: 1,
          }}
        >
          {t("product")}
        </Typography>
        <Typography sx={{ fontSize: 13, color: "#6ab4e8", letterSpacing: "0.06em", mb: 0.75 }}>
          {t("tagline")}
        </Typography>
        <Typography sx={{ fontSize: 11, color: "#3d607a", letterSpacing: "0.12em", fontStyle: "italic" }}>
          {t("subtitle")}
        </Typography>
      </Box>

      <Box
        sx={{
          height: "1px",
          mb: 2.5,
          background: "linear-gradient(90deg, transparent, #1c4080, transparent)",
        }}
      />

      <Box component="form" onSubmit={submit} display="flex" flexDirection="column" gap="14px">
        <Box sx={fieldSx}>
          <PersonOutlineIcon sx={iconSx} />
          <InputBase
            value={account}
            onChange={(e) => setAccount(e.target.value)}
            placeholder={t("accountPlaceholder")}
            autoComplete="username"
            inputProps={{ "aria-label": t("accountPlaceholder") }}
            sx={inputSx}
          />
        </Box>
        <Box sx={fieldSx}>
          <LockOutlinedIcon sx={iconSx} />
          <InputBase
            type={showPassword ? "text" : "password"}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder={t("passwordPlaceholder")}
            autoComplete="current-password"
            inputProps={{ "aria-label": t("passwordPlaceholder") }}
            sx={inputSx}
          />
          <IconButton
            type="button"
            aria-label={showPassword ? t("hidePassword") : t("showPassword")}
            onClick={() => setShowPassword((v) => !v)}
            size="small"
            sx={{ color: "#445d7a", p: 0.25, "&:hover": { color: "#94b4d4" } }}
          >
            {showPassword ? <VisibilityIcon sx={{ fontSize: 15 }} /> : <VisibilityOffIcon sx={{ fontSize: 15 }} />}
          </IconButton>
        </Box>
        <Box sx={fieldSx}>
          <BusinessOutlinedIcon sx={iconSx} />
          <InputBase
            value={tenant}
            onChange={(e) => setTenant(e.target.value)}
            placeholder={t("tenantPlaceholder")}
            autoComplete="organization"
            inputProps={{ "aria-label": t("tenantPlaceholder") }}
            sx={inputSx}
          />
        </Box>
        <Box
          component="button"
          type="submit"
          sx={{
            mt: 1,
            height: 48,
            width: "100%",
            borderRadius: "8px",
            color: "#fff",
            fontWeight: 700,
            fontSize: "14.5px",
            letterSpacing: "0.18em",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            gap: 1,
            cursor: "pointer",
            background: "linear-gradient(180deg, #1a6ed4 0%, #0c3d93 100%)",
            border: "1px solid rgba(40,120,230,0.55)",
            boxShadow: "0 4px 28px rgba(14,80,210,0.4), inset 0 1px 0 rgba(255,255,255,0.18)",
            "&:hover": { filter: "brightness(1.1)" },
          }}
        >
          {t("submit")}
          <ArrowForwardIcon sx={{ fontSize: 16 }} />
        </Box>
      </Box>

      <Typography sx={{ mt: 2.5, textAlign: "center", fontSize: 11, color: "#3a5070", lineHeight: 1.6 }}>
        {t("termsPrefix")}{" "}
        <Box component="span" sx={{ color: "#3a78c4", cursor: "pointer" }}>
          {t("terms")}
        </Box>{" "}
        {t("termsMid")}{" "}
        <Box component="span" sx={{ color: "#3a78c4", cursor: "pointer" }}>
          {t("privacy")}
        </Box>
      </Typography>
    </Box>
  );
}

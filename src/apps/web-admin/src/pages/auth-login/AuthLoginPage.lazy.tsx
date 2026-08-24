/**
 * 模块：src/apps/web-admin/src/pages/auth-login/AuthLoginPage.lazy.tsx
 * 作用：Ax OS 登录页（桌面 3:2 左卡右拓扑 / 窄屏仅表单）
 * 怎么用：router/modules/auth-login lazy · layoutId=auth · /login
 * 解决：V-01 1:1 复刻 Make PageLogin；禁止用简版居中玻璃卡替换
 * 上游：layout/modules/auth · LoginFormCard · HubDiagram
 * 下游：mvp-session · /city 或 /platform/tenants
 * 关联：plan Step1 · V-01 · V-02
 */
import Box from "@mui/material/Box";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useT } from "@/i18n/core/useT";
import { HubDiagram } from "@/pages/auth-login/components/HubDiagram";
import { LoginFormCard } from "@/pages/auth-login/components/LoginFormCard";
import { resolveLoginDestination } from "@/pages/auth-login/resolveLoginDestination";
import { useAuthLoginStore } from "@/store/modules/auth-login/auth-login.store";
import { useMvpSessionStore } from "@/store/modules/mvp-session/mvp-session.store";

const MOBILE_MAX = 768;
const CANVAS_W = 1440;
const CANVAS_H = 960;

/**
 * 功能：Ax OS 登录全屏页。
 * 业务含义：进门仪式 + 账号分端；桌面必须同时看到表单与智能中枢图。
 * 上游：router auth.login。
 * 下游：mvp-session · navigate。
 */
export default function AuthLoginPage() {
  const { t } = useT("auth-login");
  const navigate = useNavigate();
  const setRole = useMvpSessionStore((s) => s.setRole);
  const setSurface = useMvpSessionStore((s) => s.setSurface);
  const setTenantId = useMvpSessionStore((s) => s.setTenantId);
  const setLastAccount = useAuthLoginStore((s) => s.setLastAccount);
  const [scale, setScale] = useState(1);
  const [mobile, setMobile] = useState(false);

  useEffect(() => {
    const compute = () => {
      const vw = window.innerWidth;
      const vh = window.innerHeight;
      setMobile(vw < MOBILE_MAX);
      const next = Math.min(1, vw / CANVAS_W, vh / CANVAS_H);
      setScale(Math.max(0.5, next));
    };
    compute();
    window.addEventListener("resize", compute);
    return () => window.removeEventListener("resize", compute);
  }, []);

  const onLogin = (account: string, tenant: string) => {
    const dest = resolveLoginDestination(account);
    setLastAccount(account);
    setRole(dest.role);
    setSurface(dest.surface);
    if (tenant.trim()) setTenantId(tenant.trim());
    navigate(dest.path);
  };

  const glow = (
    <Box sx={{ position: "absolute", inset: 0, pointerEvents: "none", overflow: "hidden" }}>
      <Box
        sx={{
          position: "absolute",
          top: "40%",
          left: "30%",
          width: 800,
          height: 500,
          borderRadius: "50%",
          bgcolor: "#0b2d7a",
          opacity: 0.25,
          filter: "blur(160px)",
          transform: "translate(-50%, -50%)",
        }}
      />
      <Box
        sx={{
          position: "absolute",
          top: "50%",
          right: "15%",
          width: 560,
          height: 560,
          borderRadius: "50%",
          bgcolor: "#0552b3",
          opacity: 0.2,
          filter: "blur(120px)",
          transform: "translateY(-50%)",
        }}
      />
    </Box>
  );

  if (mobile) {
    return (
      <Box
        component="main"
        aria-label={t("ariaMain")}
        sx={{
          minHeight: "100vh",
          width: "100%",
          bgcolor: "#010510",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          py: 4,
          px: 2.5,
          position: "relative",
        }}
      >
        {glow}
        <Box sx={{ position: "relative", zIndex: 1, width: "100%", maxWidth: 360 }}>
          <LoginFormCard onLogin={onLogin} />
        </Box>
      </Box>
    );
  }

  return (
    <Box
      component="main"
      aria-label={t("ariaMain")}
      sx={{
        height: "100vh",
        width: "100%",
        bgcolor: "#010510",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        overflow: "hidden",
        position: "relative",
      }}
    >
      {glow}
      <Box
        sx={{
          position: "relative",
          width: "88vw",
          maxWidth: CANVAS_W,
          aspectRatio: "3 / 2",
          display: "flex",
          flexShrink: 0,
          transform: `scale(${scale})`,
          transformOrigin: "center",
        }}
      >
        <Box
          sx={{
            width: "37%",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            transform: "translateX(-18%)",
          }}
        >
          <Box sx={{ width: "100%", maxWidth: 340, transform: "scale(1.32)", transformOrigin: "center" }}>
            <LoginFormCard onLogin={onLogin} />
          </Box>
        </Box>
        <Box
          aria-hidden={false}
          data-testid="ax-hub-diagram"
          sx={{
            flex: 1,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            transform: "translateX(18%) scale(1.15)",
            transformOrigin: "center",
          }}
        >
          <HubDiagram />
        </Box>
      </Box>
    </Box>
  );
}

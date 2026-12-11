/**
 * 入口：Registry 路由组装（契约：modules 下 pages + registry）。
 */
import React from "react";
import ReactDOM from "react-dom/client";
import { createBrowserRouter, RouterProvider } from "react-router-dom";
import { ThemeProvider, createTheme } from "@mui/material/styles";
import App from "./App";
import { FRONTEND_MODULE_REGISTRY } from "./platform/registry";
import HomePage from "./modules/shell/pages/HomePage";
import NewTargetPage from "./modules/wizard/pages/NewTargetPage";
import TargetsPage from "./modules/targets/pages/TargetsPage";
import EvidencePage from "./modules/targets/pages/EvidencePage";
import CapabilitiesPage from "./modules/capabilities/pages/CapabilitiesPage";
import ReviewPage from "./modules/capabilities/pages/ReviewPage";
import JobPage from "./modules/jobs/pages/JobPage";
import VerifyPage from "./modules/verify/pages/VerifyPage";
import PoolPage from "./modules/pool/pages/PoolPage";
import AuditPage from "./modules/audit/pages/AuditPage";
import AgentsPage from "./modules/settings/pages/AgentsPage";
import ReaLocalPage from "./modules/settings/pages/ReaLocalPage";
import GithubConfigPage from "./modules/settings/pages/GithubConfigPage";
import StatusCodesPage from "./modules/settings/pages/StatusCodesPage";
import SodPage from "./modules/settings/pages/SodPage";
import ProjectsPage from "./modules/projects/pages/ProjectsPage";
import NewProjectPage from "./modules/projects/pages/NewProjectPage";
import MapPage from "./modules/projects/pages/MapPage";
import SuspectsPage from "./modules/projects/pages/SuspectsPage";
import WorkbenchPage from "./modules/projects/pages/WorkbenchPage";
import BrowserExploreWorkbenchPage from "./modules/projects/pages/BrowserExploreWorkbenchPage";
import PriorDeskPage from "./modules/projects/pages/PriorDeskPage";
import WarehousePage from "./modules/projects/pages/WarehousePage";

const EXPECTED_MODULES = 23;
if (FRONTEND_MODULE_REGISTRY.length !== EXPECTED_MODULES) {
  throw new Error(
    `FRONTEND_MODULE_REGISTRY 须 ${EXPECTED_MODULES} 条，实际 ${FRONTEND_MODULE_REGISTRY.length}`,
  );
}

const router = createBrowserRouter([
  {
    path: "/",
    element: <App />,
    children: [
      { index: true, element: <HomePage /> },
      { path: "projects", element: <ProjectsPage /> },
      { path: "projects/new", element: <NewProjectPage /> },
      { path: "projects/:id/map", element: <MapPage /> },
      { path: "projects/:id/suspects", element: <SuspectsPage /> },
      { path: "projects/:id/workbench", element: <WorkbenchPage /> },
      { path: "projects/:id/browser-explore", element: <BrowserExploreWorkbenchPage /> },
      { path: "projects/:id/prior", element: <PriorDeskPage /> },
      { path: "projects/:id/warehouse", element: <WarehousePage /> },
      { path: "wizard/new-target", element: <NewTargetPage /> },
      { path: "targets", element: <TargetsPage /> },
      { path: "targets/:id/evidence", element: <EvidencePage /> },
      { path: "capabilities", element: <CapabilitiesPage /> },
      { path: "capabilities/:id/review", element: <ReviewPage /> },
      { path: "jobs/:id", element: <JobPage /> },
      { path: "verify/:suiteId", element: <VerifyPage /> },
      { path: "pool", element: <PoolPage /> },
      { path: "audit", element: <AuditPage /> },
      { path: "settings/agents", element: <AgentsPage /> },
      { path: "settings/rea", element: <ReaLocalPage /> },
      { path: "settings/github", element: <GithubConfigPage /> },
      { path: "settings/status-codes", element: <StatusCodesPage /> },
      { path: "settings/sod", element: <SodPage /> },
    ],
  },
]);

const theme = createTheme({
  palette: {
    mode: "light",
    primary: { main: "#1B4F72" },
    text: { primary: "#1A2332", secondary: "#3E5166" },
  },
  typography: {
    fontFamily: '"PingFang SC", "Noto Sans SC", "Microsoft YaHei", "Source Han Sans SC", sans-serif',
    fontSize: 16,
    h4: { fontSize: "2rem", fontWeight: 800, lineHeight: 1.3, letterSpacing: "-0.01em" },
    h5: { fontSize: "1.75rem", fontWeight: 800, lineHeight: 1.35 },
    h6: { fontSize: "1.375rem", fontWeight: 800, lineHeight: 1.4 },
    subtitle1: { fontSize: "1.125rem", fontWeight: 600, lineHeight: 1.6 },
    body1: { fontSize: "1.0625rem", lineHeight: 1.7 },
    body2: { fontSize: "1rem", lineHeight: 1.65 },
    caption: { fontSize: "0.9375rem", lineHeight: 1.55 },
    button: { fontSize: "1rem", fontWeight: 700, textTransform: "none" },
  },
  components: {
    MuiCssBaseline: {
      styleOverrides: { body: { fontSize: "1.0625rem" } },
    },
    MuiToolbar: {
      styleOverrides: { root: { minHeight: 72, "@media (min-width:600px)": { minHeight: 72 } } },
    },
    MuiTableCell: {
      styleOverrides: {
        root: { fontSize: "1.0625rem", lineHeight: 1.55, padding: "14px 18px", color: "#1A2332" },
        head: {
          fontWeight: 800,
          fontSize: "1.0625rem",
          color: "#1B4F72",
          backgroundColor: "#F3F6F9",
        },
        sizeSmall: { fontSize: "1rem", padding: "12px 16px" },
      },
    },
    MuiButton: {
      styleOverrides: {
        root: { fontSize: "1rem", fontWeight: 700, padding: "8px 18px", borderRadius: 8 },
        sizeSmall: { fontSize: "0.975rem", padding: "7px 14px" },
        sizeLarge: { fontSize: "1.125rem", padding: "10px 22px" },
      },
    },
    MuiChip: {
      styleOverrides: {
        root: { height: 32, fontWeight: 700 },
        label: { fontSize: "0.975rem", fontWeight: 700, paddingLeft: 12, paddingRight: 12 },
        sizeSmall: { height: 30 },
        labelSmall: { fontSize: "0.9375rem", paddingLeft: 10, paddingRight: 10 },
      },
    },
    MuiListItemButton: {
      styleOverrides: { root: { paddingTop: 14, paddingBottom: 14, paddingLeft: 22, paddingRight: 18 } },
    },
    MuiListItemText: {
      styleOverrides: { primary: { fontSize: "1.125rem", fontWeight: 700, lineHeight: 1.45 } },
    },
    MuiAlert: {
      styleOverrides: { message: { fontSize: "1.0625rem", lineHeight: 1.65 } },
    },
    MuiTab: {
      styleOverrides: {
        root: { fontSize: "1.0625rem", fontWeight: 700, minHeight: 52, textTransform: "none" },
      },
    },
  },
});

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <ThemeProvider theme={theme}>
      <RouterProvider router={router} />
    </ThemeProvider>
  </React.StrictMode>,
);

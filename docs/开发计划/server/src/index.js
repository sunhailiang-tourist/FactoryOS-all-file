/**
 * 开发计划系统 · 轻 Node 入口
 * 托管 API + 生产态 web/dist；开发态由 Vite 代理
 */
import express from "express";
import cookieParser from "cookie-parser";
import cors from "cors";
import path from "node:path";
import fs from "node:fs";
import { fileURLToPath } from "node:url";
import { authMiddleware } from "./auth.js";
import { auditMiddleware, installAuditTriggers } from "./audit.js";
import routes from "./routes.js";
import { DB_PATH } from "./db.js";
import { UPLOAD_ROOT } from "./uploads.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, "../..");
const DIST = path.join(ROOT, "web/dist");
const PORT = Number(process.env.PORT || 8790);

const app = express();
app.use(
  cors({
    origin: true,
    credentials: true,
  })
);
app.use(express.json({ limit: "4mb" }));
app.use(cookieParser());
installAuditTriggers();
app.use(authMiddleware);
app.use(auditMiddleware);

app.use("/api", routes);

if (fs.existsSync(DIST)) {
  app.use(express.static(DIST));
  app.get(/^(?!\/api).*/, (_req, res) => {
    res.sendFile(path.join(DIST, "index.html"));
  });
}

app.listen(PORT, () => {
  console.log(`[devplan] http://127.0.0.1:${PORT}`);
  console.log(`[devplan] db ${DB_PATH}`);
  console.log(`[devplan] uploads ${UPLOAD_ROOT}`);
  console.log(`[devplan] static ${fs.existsSync(DIST) ? DIST : "(none — use Vite :5173)"}`);
});

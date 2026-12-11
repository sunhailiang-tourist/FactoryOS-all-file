/**
 * 报销台账本地服务（Node）
 * 根目录锁死为本文件夹；上传直接写入 年/月/日/报销名/付款截图|发票
 * 启动：npm start  →  http://127.0.0.1:8765/
 */
import express from "express";
import multer from "multer";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = __dirname;
const HOST = "127.0.0.1";
const PORT = 8765;
const LEDGER = path.join(ROOT, "ledger-data.json");

const app = express();
app.use(express.json({ limit: "5mb" }));

function safeJoin(rel) {
  const cleaned = String(rel || "")
    .replace(/\\/g, "/")
    .replace(/^\/+/, "")
    .split("/")
    .filter((p) => p && p !== "." && p !== "..");
  const abs = path.resolve(ROOT, ...cleaned);
  if (!abs.startsWith(ROOT)) throw new Error("路径越界");
  return abs;
}

function sanitizeName(name) {
  return path
    .basename(String(name || "file"))
    .replace(/[\\/:*?"<>|\x00-\x1f]/g, "_")
    .trim()
    .slice(0, 120) || `file-${Date.now()}`;
}

const upload = multer({
  storage: multer.memoryStorage(),
  limits: { fileSize: 40 * 1024 * 1024 },
});

app.get("/api/ping", (_req, res) => {
  res.json({ ok: true, root: ROOT });
});

app.get("/api/ledger", (_req, res) => {
  try {
    if (!fs.existsSync(LEDGER)) {
      const empty = { version: 1, items: [], monthTags: {} };
      fs.writeFileSync(LEDGER, JSON.stringify(empty, null, 2) + "\n", "utf8");
      return res.json(empty);
    }
    res.json(JSON.parse(fs.readFileSync(LEDGER, "utf8")));
  } catch (err) {
    res.status(500).json({ ok: false, error: String(err.message || err) });
  }
});

app.put("/api/ledger", (req, res) => {
  try {
    if (!req.body || typeof req.body !== "object") {
      return res.status(400).json({ ok: false, error: "ledger 必须是对象" });
    }
    fs.writeFileSync(LEDGER, JSON.stringify(req.body, null, 2) + "\n", "utf8");
    res.json({ ok: true });
  } catch (err) {
    res.status(500).json({ ok: false, error: String(err.message || err) });
  }
});

app.post("/api/mkdir", (req, res) => {
  try {
    const dir = safeJoin(req.body?.path || "");
    fs.mkdirSync(dir, { recursive: true });
    res.json({ ok: true, path: path.relative(ROOT, dir).split(path.sep).join("/") });
  } catch (err) {
    res.status(400).json({ ok: false, error: String(err.message || err) });
  }
});

app.post("/api/upload", upload.single("file"), (req, res) => {
  try {
    if (!req.file) return res.status(400).json({ ok: false, error: "缺少 file" });
    const dirRel = req.body?.dir || "";
    const dir = safeJoin(dirRel);
    fs.mkdirSync(dir, { recursive: true });
    let name = sanitizeName(req.file.originalname);
    let dest = path.join(dir, name);
    if (fs.existsSync(dest)) {
      const ext = path.extname(name);
      const stem = path.basename(name, ext);
      name = `${stem}-${Date.now().toString(36)}${ext}`;
      dest = path.join(dir, name);
    }
    fs.writeFileSync(dest, req.file.buffer);
    const relativePath = path.relative(ROOT, dest).split(path.sep).join("/");
    res.json({
      ok: true,
      name,
      relativePath,
      mime: req.file.mimetype || "application/octet-stream",
    });
  } catch (err) {
    res.status(400).json({ ok: false, error: String(err.message || err) });
  }
});

app.delete("/api/file", (req, res) => {
  try {
    const rel = req.query.path || "";
    const target = safeJoin(decodeURIComponent(String(rel)));
    if (!fs.existsSync(target) || !fs.statSync(target).isFile()) {
      return res.status(404).json({ ok: false, error: "文件不存在" });
    }
    fs.unlinkSync(target);
    res.json({ ok: true });
  } catch (err) {
    res.status(400).json({ ok: false, error: String(err.message || err) });
  }
});

app.use(express.static(ROOT, { etag: false, maxAge: 0 }));

app.listen(PORT, HOST, () => {
  console.log(`报销台账：http://${HOST}:${PORT}/`);
  console.log(`根目录：${ROOT}`);
});

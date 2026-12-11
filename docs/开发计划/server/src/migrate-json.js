/**
 * 将封存/根目录 data.json 迁入 SQLite（项目+任务；无树则建根枝）
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { db, id, nowIso } from "./db.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, "../..");
const candidates = [
  path.join(ROOT, "data.json"),
  path.join(ROOT, "_archive/v1-timeline/data.json"),
];

const src = candidates.find((p) => fs.existsSync(p));
if (!src) {
  console.log("无 data.json 可迁移");
  process.exit(0);
}

const raw = JSON.parse(fs.readFileSync(src, "utf8"));
const projects = raw.projects || [];
const t = nowIso();
const done = db.prepare("SELECT value FROM migrate_meta WHERE key='data_json'").get();
if (done) {
  console.log("已迁移过，跳过。若需重迁请清库。");
  process.exit(0);
}

const insertProject = db.prepare(
  "INSERT OR IGNORE INTO projects(id,name,summary,created_at,updated_at) VALUES(?,?,?,?,?)"
);
const insertBranch = db.prepare(
  `INSERT OR IGNORE INTO branches(id,project_id,parent_id,title,scenario,value_score,estimate_days,estimate_cost,owner_user_id,quality_bar,status,approved_at,approved_by,note,created_at,updated_at)
   VALUES(?,?,NULL,?,?,3,0,0,NULL,'可用','approved',?,?, '',?,?)`
);
const insertTask = db.prepare(
  `INSERT OR IGNORE INTO tasks(id,project_id,branch_id,title,description,sealed,sealed_at,nodes_json,created_at,updated_at)
   VALUES(?,?,?,?,?,?,?,?,?,?)`
);

const tx = db.transaction(() => {
  for (const p of projects) {
    const pid = p.id || id("proj");
    insertProject.run(pid, p.name || "未命名项目", p.summary || "", p.createdAt || t, t);
    const rootId = id("br");
    insertBranch.run(rootId, pid, p.name || "项目根", "迁移根", t, null, t, t);
    for (const task of p.tasks || []) {
      insertTask.run(
        task.id || id("task"),
        pid,
        rootId,
        task.title || "任务",
        task.description || "",
        task.sealed ? 1 : 0,
        task.sealedAt || null,
        JSON.stringify(task.nodes || []),
        task.createdAt || t,
        t
      );
    }
  }
  db.prepare("INSERT INTO migrate_meta(key,value) VALUES('data_json',?)").run(src);
});

tx();
console.log(`已从 ${src} 迁移 ${projects.length} 个项目`);

/**
 * 开发计划 SPA
 * 路由：/ = 项目列表首页；/projects/:id = 独立项目页
 */
import "./styles.css";
import { api, getToken } from "./api.js";

const GRID_MAX = 16;
const state = {
  user: null,
  view: "boot", // boot | auth | home | project
  projects: [],
  projectId: null,
  project: null,
  tree: [],
  branches: [],
  links: [],
  users: [],
  assists: [],
  mode: "full", // full | skeleton
  subview: "tree", // tree | branchTasks | contrib
  selectedBranchId: null,
  tasks: [],
  filterBranchId: null,
  editingTask: null,
  weightPersonId: null,
  route: { name: "home", projectId: null },
  duty: null,
  dutyLoaded: false,
  dutyStream: null,
  dutyPopCollapsed: false,
  dutySeenAlertIds: [],
  dutyModal: false,
  dutyOpenTaskId: "",
  workOpen: false,
  workTab: "week",
  workScope: "mine",
  workWeek: "",
  workDetailId: "",
  workForm: false,
  workPack: null,
  workDetail: null,
};

const app = document.getElementById("app");

function esc(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function toast(msg) {
  let el = document.getElementById("toast");
  if (!el) {
    el = document.createElement("div");
    el.id = "toast";
    document.body.appendChild(el);
  }
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.remove("show"), 2200);
}

function canManage() {
  return state.user && (state.user.role === "superadmin" || state.user.role === "manager");
}

function isSuper() {
  return state.user?.role === "superadmin";
}

function roleLabel(role) {
  return { superadmin: "超管", manager: "管理者", member: "成员" }[role] || role;
}

function userName(id) {
  const u = state.users.find((x) => x.id === id);
  return u ? u.displayName : "未指定";
}

/** 解析路径 → 路由对象 */
function parsePath(pathname = location.pathname) {
  const path = (pathname || "/").replace(/\/+$/, "") || "/";
  const node = path.match(/^\/projects\/([^/]+)\/branches\/([^/]+)$/);
  if (node) {
    return {
      name: "project",
      projectId: decodeURIComponent(node[1]),
      tab: "tasks",
      branchId: decodeURIComponent(node[2]),
    };
  }
  const m = path.match(/^\/projects\/([^/]+)(?:\/(tasks))?$/);
  if (m) {
    return {
      name: "project",
      projectId: decodeURIComponent(m[1]),
      tab: m[2] || null,
    };
  }
  // 旧链接 /contrib → 项目页（团队权重在二级 tab）
  const legacy = path.match(/^\/projects\/([^/]+)\/contrib$/);
  if (legacy) {
    return { name: "project", projectId: decodeURIComponent(legacy[1]), tab: null, mode: "skeleton" };
  }
  if (path === "/" || path === "/home" || path === "/projects") {
    return { name: "home", projectId: null, tab: null };
  }
  return { name: "home", projectId: null, tab: null, unknown: true };
}

function pathFor(route) {
  if (route.name === "project" && route.projectId) {
    const base = `/projects/${encodeURIComponent(route.projectId)}`;
    if (route.tab === "tasks" && route.branchId) {
      return `${base}/branches/${encodeURIComponent(route.branchId)}`;
    }
    if (route.tab === "tasks") return `${base}/tasks`;
    return base;
  }
  return "/";
}

function navigate(to, { replace = false } = {}) {
  const route = typeof to === "string" ? parsePath(to) : to;
  const path = pathFor(route);
  if (replace) history.replaceState(route, "", path);
  else if (location.pathname !== path) history.pushState(route, "", path);
  return applyRoute(route);
}

async function applyRoute(route = parsePath()) {
  if (route.unknown) {
    history.replaceState({ name: "home" }, "", "/");
    route = { name: "home", projectId: null, tab: null };
  }
  state.route = route;

  if (!state.user) {
    state.view = "auth";
    state.authMode = state.authMode || "login";
    render();
    return;
  }
  if (state.user.mustChangePassword) {
    state.view = "auth";
    state.authMode = "change";
    render();
    return;
  }

  if (route.name === "project") {
    await loadProjectPage(route.projectId, route.tab, {
      mode: route.mode,
      branchId: route.branchId,
    });
    return;
  }
  await loadHomePage();
}

async function ensureWorkspaceMeta() {
  if (state._metaLoaded) {
    state.assists = (await api.myAssists()).assists;
    return;
  }
  const [{ projects }, { users }, { assists }] = await Promise.all([
    api.projects(),
    api.users(),
    api.myAssists(),
  ]);
  state.projects = projects;
  state.users = users;
  state.assists = assists;
  state._metaLoaded = true;
}

async function loadHomePage() {
  await ensureWorkspaceMeta();
  // 刷新项目列表
  state.projects = (await api.projects()).projects;
  state.assists = (await api.myAssists()).assists;
  state.view = "home";
  state.projectId = null;
  state.project = null;
  state.subview = "tree";
  document.body.setAttribute("data-view", "home");
  document.title = "项目列表 · 开发计划";
  render();
}

function applyBranchPack(data) {
  state.tree = data.tree;
  state.branches = data.branches;
  state.links = data.links || [];
}

async function loadProjectPage(projectId, tab = null, opts = {}) {
  await ensureWorkspaceMeta();
  if (!state.projects.some((p) => p.id === projectId)) {
    state.projects = (await api.projects()).projects;
  }
  const found = state.projects.find((p) => p.id === projectId);
  if (!found) {
    toast("项目不存在");
    return navigate("/", { replace: true });
  }
  const sameProject = state.projectId === projectId && state.view === "project";
  state.projectId = projectId;
  state.project = found;
  if (!sameProject) {
    state.mode = opts.mode === "skeleton" ? "skeleton" : "full";
    state.selectedBranchId = null;
    state.filterBranchId = null;
    state.subview = "tree";
    applyBranchPack(await api.branches(projectId));
  } else if (opts.mode === "skeleton") {
    state.mode = "skeleton";
  }

  if (tab === "tasks") {
    state.subview = "branchTasks";
    if (opts.branchId) {
      state.filterBranchId = opts.branchId;
      state.selectedBranchId = opts.branchId;
    }
    if (state.filterBranchId && !state.branches.some((b) => b.id === state.filterBranchId)) {
      toast("这个节点不存在");
      return navigate({ name: "project", projectId }, { replace: true });
    }
  } else state.subview = "tree";

  state.view = "project";
  document.body.setAttribute("data-view", "project");
  const nodeTitle = state.branches.find((b) => b.id === state.filterBranchId)?.title;
  document.title =
    tab === "tasks" && nodeTitle ? `${nodeTitle} · 任务管理` : `${found.name} · 开发计划`;
  render();
}

/** 首页 */
function enterHome({ replace = false } = {}) {
  return navigate({ name: "home" }, { replace });
}

/** 项目页（独立路由） */
function enterProject(projectId, { replace = false } = {}) {
  return navigate({ name: "project", projectId }, { replace });
}

async function boot() {
  window.addEventListener("popstate", () => {
    applyRoute(parsePath());
  });
  try {
    const boot = await api.bootstrap();
    if (boot.needsSetup) {
      state.view = "auth";
      state.authMode = "setup";
      render();
      return;
    }
    if (boot.me) {
      state.user = boot.me;
      if (boot.me.mustChangePassword) {
        state.view = "auth";
        state.authMode = "change";
        render();
        return;
      }
      await applyRoute(parsePath());
      return;
    }
    state.view = "auth";
    state.authMode = "login";
    render();
  } catch (e) {
    state.view = "auth";
    state.authMode = "login";
    state.bootError = e.message;
    render();
  }
}

function render() {
  if (state.view === "auth") return renderAuth();
  if (state.view === "home") return renderHome();
  if (state.view === "project") return renderProject();
  app.innerHTML = `<div class="auth-screen"><p>加载中…</p></div>`;
}

function renderAuth() {
  document.body.removeAttribute("data-view");
  const mode = state.authMode || "login";
  const title =
    mode === "setup" ? "创建超管" : mode === "change" ? "首次改密" : "登录";
  app.innerHTML = `
    <div class="auth-screen">
      <form class="auth-card" id="authForm">
        <h1>${esc(title)}</h1>
        <p class="auth-tagline">开发计划 · 围绕目标，只做有价值的事。成本清晰，努力可见。</p>
        ${state.bootError ? `<div class="auth-error">${esc(state.bootError)}</div>` : ""}
        <div class="auth-error" id="authErr" hidden></div>
        ${
          mode === "change"
            ? `<div class="field"><label>新密码</label><input name="newPassword" type="password" required minlength="6" /></div>
               <div class="field"><label>确认新密码</label><input name="confirm" type="password" required minlength="6" /></div>`
            : `<div class="field"><label>用户名</label><input name="username" required autocomplete="username" /></div>
               <div class="field"><label>密码</label><input name="password" type="password" required autocomplete="current-password" /></div>
               ${mode === "setup" ? `<div class="field"><label>显示名</label><input name="displayName" placeholder="可选" /></div>` : ""}`
        }
        <button class="btn btn-primary" type="submit">${mode === "setup" ? "创建并进入" : mode === "change" ? "保存密码" : "登录"}</button>
      </form>
    </div>`;
  document.getElementById("authForm").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const err = document.getElementById("authErr");
    try {
      if (mode === "setup") {
        const { user } = await api.setup({
          username: fd.get("username"),
          password: fd.get("password"),
          displayName: fd.get("displayName"),
        });
        state.user = user;
        await applyRoute(parsePath());
      } else if (mode === "change") {
        if (fd.get("newPassword") !== fd.get("confirm")) throw new Error("两次密码不一致");
        const { user } = await api.changePassword({ newPassword: fd.get("newPassword") });
        state.user = user;
        await applyRoute(parsePath());
      } else {
        const { user } = await api.login({
          username: fd.get("username"),
          password: fd.get("password"),
        });
        state.user = user;
        if (user.mustChangePassword) {
          state.authMode = "change";
          render();
          return;
        }
        await applyRoute(parsePath());
      }
    } catch (ex) {
      err.hidden = false;
      err.textContent = ex.message;
    }
  };
}

const AUDIT_ACTION = { create: "新增", update: "修改", delete: "删除", read: "查看" };

function auditTime(iso) {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso || "");
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getMonth() + 1}月${d.getDate()}日 ${p(d.getHours())}:${p(d.getMinutes())}`;
}

function auditChangesHtml(ev) {
  return (ev.changes || [])
    .slice(0, 6)
    .map((c) => {
      const from = c.from ? `<em>${esc(c.from)}</em>` : "";
      const to = c.to ? `<strong>${esc(c.to)}</strong>` : "";
      const arrow = from && to ? " → " : "";
      return `<div class="audit-change"><span>${esc(c.label || "")}</span>${from}${arrow}${to}</div>`;
    })
    .join("");
}

function openAuditCenter() {
  const modal = document.getElementById("projectModal");
  const overlay = document.getElementById("overlay");
  if (!modal || !overlay) return;
  modal.className = "modal audit-modal open";
  overlay.className = "overlay open";
  let scope = "mine";
  let action = "";
  let userId = "";
  let items = [];
  let next = null;
  let loading = false;

  const close = () => {
    modal.className = "modal";
    modal.innerHTML = "";
    overlay.className = "overlay";
    overlay.onclick = null;
  };

  const paint = () => {
    const chips = ["", "create", "update", "delete", "read"]
      .map((key) => {
        const label = key ? AUDIT_ACTION[key] : "全部";
        return `<button class="chip ${action === key ? "active" : ""}" type="button" data-audit-action="${key}">${label}</button>`;
      })
      .join("");
    const people = isSuper()
      ? `<select id="auditScope" class="audit-select">
          <option value="mine" ${scope === "mine" ? "selected" : ""}>只看我的</option>
          <option value="all" ${scope === "all" && !userId ? "selected" : ""}>所有人</option>
          ${(state.users || [])
            .map(
              (u) =>
                `<option value="user:${esc(u.id)}" ${userId === u.id ? "selected" : ""}>${esc(u.displayName)}</option>`
            )
            .join("")}
        </select>`
      : "";
    const rows = items
      .map((ev) => {
        const who =
          scope === "all"
            ? `<span class="audit-who">${esc(ev.actor?.displayName || "未知账号")}</span>`
            : "";
        const fail = ev.ok ? "" : `<span class="audit-fail">未成功</span>`;
        return `<article class="audit-item ${ev.ok ? "" : "is-fail"}">
          <div class="audit-item-top">
            <span class="audit-pill ${esc(ev.action)}">${esc(AUDIT_ACTION[ev.action] || ev.action)}</span>
            <span class="audit-feature">${esc(ev.feature || "")}</span>
            ${who}${fail}
            <time>${esc(auditTime(ev.at))}</time>
          </div>
          <div class="audit-sum">${esc(ev.summary || "")}</div>
          ${auditChangesHtml(ev)}
        </article>`;
      })
      .join("");
    modal.innerHTML = `
      <div class="audit-head">
        <div>
          <h3>个人中心</h3>
          <p class="audit-hint">${scope === "mine" ? "这里只显示你自己的操作。" : "正在查看所有账号的操作。"}</p>
        </div>
        <button class="btn btn-ghost btn-sm" id="auditClose" type="button">关闭</button>
      </div>
      <div class="audit-tools">${people}${chips}</div>
      <div class="audit-list">
        ${rows || `<div class="audit-empty">${loading ? "正在读取…" : "还没有操作记录"}</div>`}
      </div>
      ${next ? `<button class="btn btn-ghost btn-sm audit-more" id="auditMore" type="button">更早的记录</button>` : ""}`;
    document.getElementById("auditClose").onclick = close;
    modal.querySelectorAll("[data-audit-action]").forEach((btn) => {
      btn.onclick = () => {
        action = btn.getAttribute("data-audit-action") || "";
        load(true);
      };
    });
    const scopeEl = document.getElementById("auditScope");
    if (scopeEl) {
      scopeEl.onchange = () => {
        const value = scopeEl.value;
        if (value === "mine") {
          scope = "mine";
          userId = "";
        } else if (value === "all") {
          scope = "all";
          userId = "";
        } else {
          scope = "all";
          userId = value.slice(5);
        }
        load(true);
      };
    }
    const more = document.getElementById("auditMore");
    if (more) more.onclick = () => load(false);
  };

  const load = async (reset) => {
    loading = true;
    if (reset) {
      items = [];
      next = null;
    }
    paint();
    try {
      const query = { scope, limit: 40 };
      if (action) query.action = action;
      if (scope === "all" && userId) query.userId = userId;
      if (!reset && next) {
        query.beforeAt = next.at;
        query.beforeId = next.id;
      }
      const data = await api.auditEvents(query);
      const incoming = data.events || [];
      items = reset ? incoming : items.concat(incoming);
      next = data.next || null;
    } catch (err) {
      toast(err.message);
    } finally {
      loading = false;
      paint();
    }
  };

  overlay.onclick = close;
  load(true);
}

function dutyWhen(iso) {
  if (!iso) return "开始时间未定";
  const day = String(iso).slice(0, 10);
  const [y, m, d] = day.split("-");
  if (!y || !m || !d) return day;
  return `${Number(m)}月${Number(d)}日开始`;
}

function dutyTimeLine(item) {
  if (item.kind === "branch") {
    if (!item.startsAt) return "待确认";
    return dutyWhen(item.startsAt).replace("开始", "提交");
  }
  return dutyWhen(item.startsAt);
}

function dutyHeadline(item) {
  if (item.kind === "branch") return esc(item.title || "新分支");
  if (item.status === "pending") return `${esc(item.initiatorName || "有人")} ${esc(item.kindLabel || "需要你")}`;
  if (item.status === "review") return `${esc(item.assigneeName || "对方")} 已处理完毕`;
  if (item.status === "doing") return esc(item.kindLabel || "进行中");
  return `${esc(item.assigneeName || "对方")} 拒绝了`;
}

function dutyEmptyHtml() {
  return `<div class="duty-empty">
    <svg viewBox="0 0 120 88" aria-hidden="true">
      <rect x="16" y="24" width="88" height="50" rx="16" fill="#f3eee6"/>
      <rect x="28" y="14" width="64" height="46" rx="12" fill="#fff" stroke="#e6d9cc"/>
      <path d="M42 32h36M42 42h24" stroke="#ddd4c8" stroke-width="3" stroke-linecap="round"/>
      <circle cx="84" cy="60" r="14" fill="#e7f3ee"/>
      <path d="M78 60.5l3.5 3.5 8-8" fill="none" stroke="#0f6e56" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>
    <strong>这一栏还是空的</strong>
  </div>`;
}
function dutyButtonHtml() {
  const n = state.duty?.dot || 0;
  const showPop = !state.dutyPopCollapsed && (state.duty?.alerts || []).length > 0;
  return `<span class="duty-anchor">
    <button class="btn btn-ghost btn-sm" id="btnDuty" type="button">待办事项${
      n ? `<span class="duty-dot">${n > 9 ? "9+" : n}</span>` : ""
    }</button>
    <div class="duty-pop" id="dutyPop" ${showPop ? "" : "hidden"}></div>
  </span>`;
}

function dutyCardHtml(item) {
  const reason =
    item.status === "rejected" && item.rejectReason
      ? `<p>理由：${esc(item.rejectReason)}</p>`
      : "";
  const actions =
    item.kind === "branch" && item.status === "pending"
      ? `<div class="duty-card-actions">
          <button class="btn btn-primary btn-sm" type="button" data-duty-branch="${esc(item.id)}">去确认</button>
        </div>`
      : item.status === "pending"
      ? `<div class="duty-card-actions">
          <button class="btn btn-primary btn-sm" type="button" data-duty-accept="${esc(item.id)}">接受</button>
          <button class="btn btn-ghost btn-sm" type="button" data-duty-reject="${esc(item.id)}">拒绝</button>
        </div>
        <div class="duty-reject" hidden data-duty-reject-box="${esc(item.id)}">
          <textarea placeholder="写下拒绝理由" data-duty-reason="${esc(item.id)}"></textarea>
          <button class="btn btn-primary btn-sm" type="button" data-duty-reject-ok="${esc(item.id)}">提交拒绝</button>
        </div>`
      : item.status === "review"
        ? `<div class="duty-card-actions">
            <button class="btn btn-primary btn-sm" type="button" data-duty-confirm="${esc(item.id)}">确认结束</button>
            <button class="btn btn-ghost btn-sm" type="button" data-duty-open="${esc(item.id)}">打开任务</button>
          </div>`
        : item.status === "doing"
          ? `<div class="duty-card-actions">
              <button class="btn btn-primary btn-sm" type="button" data-duty-finish="${esc(item.id)}">已处理完毕</button>
              <button class="btn btn-ghost btn-sm" type="button" data-duty-open="${esc(item.id)}">打开任务</button>
            </div>`
          : `<div class="duty-card-actions">
              <button class="btn btn-ghost btn-sm" type="button" data-duty-open="${esc(item.id)}">回到任务</button>
            </div>`;
  const facts =
    item.kind === "branch"
      ? `<p>谁提的：${esc(item.initiatorName || "未记录")}</p><p>理由：${esc(item.brief || "未写")}</p>`
      : `${item.brief ? `<p>${esc(item.brief)}</p>` : ""}`;
  const when = dutyTimeLine(item);
  return `<article class="duty-card">
    <strong>${dutyHeadline(item)}</strong>
    ${item.kind === "branch" ? (when ? `<p>${esc(when)}</p>` : "") : `<p>${esc(when)} · ${esc(item.title || "未命名")}</p>`}
    ${facts}
    ${reason}
    ${actions}
  </article>`;
}

function bindDutyActions(root) {
  if (!root) return;
  root.querySelectorAll("[data-duty-accept]").forEach((btn) => {
    btn.onclick = async (e) => {
      e.stopPropagation();
      try {
        state.duty = await api.acceptDuty(btn.getAttribute("data-duty-accept"));
        toast("已接受，记入待办");
        paintDutyChrome();
      } catch (err) {
        toast(err.message);
      }
    };
  });
  root.querySelectorAll("[data-duty-reject]").forEach((btn) => {
    btn.onclick = (e) => {
      e.stopPropagation();
      const id = btn.getAttribute("data-duty-reject");
      root.querySelector(`[data-duty-reject-box="${id}"]`)?.removeAttribute("hidden");
    };
  });
  root.querySelectorAll("[data-duty-reject-ok]").forEach((btn) => {
    btn.onclick = async (e) => {
      e.stopPropagation();
      const id = btn.getAttribute("data-duty-reject-ok");
      const reason = root.querySelector(`[data-duty-reason="${id}"]`)?.value?.trim() || "";
      if (reason.length < 2) return toast("请写下拒绝理由");
      try {
        state.duty = await api.rejectDuty(id, reason);
        toast("已拒绝，理由已推给发起人");
        paintDutyChrome();
      } catch (err) {
        toast(err.message);
      }
    };
  });
  root.querySelectorAll("[data-duty-finish]").forEach((btn) => {
    btn.onclick = async (e) => {
      e.stopPropagation();
      try {
        state.duty = await api.finishDuty(btn.getAttribute("data-duty-finish"));
        toast("已告诉发起人，等对方确认");
        paintDutyChrome();
      } catch (err) {
        toast(err.message);
      }
    };
  });
  root.querySelectorAll("[data-duty-confirm]").forEach((btn) => {
    btn.onclick = async (e) => {
      e.stopPropagation();
      try {
        state.duty = await api.confirmDuty(btn.getAttribute("data-duty-confirm"));
        toast("已确认，这件事结束");
        paintDutyChrome();
      } catch (err) {
        toast(err.message);
      }
    };
  });
  root.querySelectorAll("[data-duty-open]").forEach((btn) => {
    btn.onclick = (e) => {
      e.stopPropagation();
      openDutyTarget(btn.getAttribute("data-duty-open"));
    };
  });
  root.querySelectorAll("[data-duty-branch]").forEach((btn) => {
    btn.onclick = (e) => {
      e.stopPropagation();
      openDutyTarget(btn.getAttribute("data-duty-branch"));
    };
  });
}

function dutyFind(id) {
  const bag = state.duty || {};
  return [...(bag.alerts || []), ...(bag.pending || []), ...(bag.doing || []), ...(bag.review || []), ...(bag.rejected || [])].find(
    (item) => item.id === id
  );
}

function paintDutyPop() {
  const pop = document.getElementById("dutyPop");
  const btn = document.getElementById("btnDuty");
  if (btn) {
    const n = state.duty?.dot || 0;
    btn.innerHTML = `待办事项${n ? `<span class="duty-dot">${n > 9 ? "9+" : n}</span>` : ""}`;
  }
  if (!pop) return;
  const alerts = state.duty?.alerts || [];
  if (state.dutyPopCollapsed || !alerts.length) {
    pop.setAttribute("hidden", "");
    pop.innerHTML = "";
    return;
  }
  pop.removeAttribute("hidden");
  pop.innerHTML = `<div class="duty-pop-head"><span>需要你处理</span><button type="button" class="btn btn-ghost btn-sm" id="dutyPopHide">收起</button></div>
    ${alerts.map((item) => dutyCardHtml(item)).join("")}`;
  const hide = document.getElementById("dutyPopHide");
  if (hide) hide.onclick = () => {
    state.dutyPopCollapsed = true;
    paintDutyPop();
  };
  bindDutyActions(pop);
}

function paintDutyModal() {
  if (!state.dutyModal) return;
  const modal = document.getElementById("projectModal");
  const overlay = document.getElementById("overlay");
  if (!modal || !overlay) return;
  const bag = state.duty || {};
  const tabs = [
    { id: "pending", label: "待你接受", items: bag.pending || [] },
    { id: "doing", label: "进行中", items: bag.doing || [] },
    { id: "review", label: "等你确认", items: bag.review || [] },
    { id: "rejected", label: "对方拒绝了", items: bag.rejected || [] },
  ];
  if (!tabs.some((tab) => tab.id === state.dutyTab)) state.dutyTab = "pending";
  const current = tabs.find((tab) => tab.id === state.dutyTab) || tabs[0];
  modal.className = "modal audit-modal open";
  overlay.className = "overlay open";
  modal.innerHTML = `
    <div class="audit-head">
      <div>
        <h3>待办事项</h3>
      </div>
      <button class="btn btn-ghost btn-sm" id="dutyClose" type="button">关闭</button>
    </div>
    <div class="duty-tabs">
      ${tabs
        .map(
          (tab) =>
            `<button class="duty-tab ${tab.id === current.id ? "active" : ""}" type="button" data-duty-tab="${tab.id}">${esc(tab.label)}${
              tab.items.length ? `<span>${tab.items.length}</span>` : ""
            }</button>`
        )
        .join("")}
    </div>
    <div class="audit-list">
      ${current.items.length ? current.items.map((item) => dutyCardHtml(item)).join("") : dutyEmptyHtml()}
    </div>`;
  const close = () => {
    state.dutyModal = false;
    modal.className = "modal";
    modal.innerHTML = "";
    overlay.className = "overlay";
    overlay.onclick = null;
  };
  document.getElementById("dutyClose").onclick = close;
  overlay.onclick = close;
  modal.querySelectorAll("[data-duty-tab]").forEach((btn) => {
    btn.onclick = () => {
      state.dutyTab = btn.getAttribute("data-duty-tab") || "pending";
      paintDutyModal();
    };
  });
  bindDutyActions(modal);
}

async function openDutyTarget(id) {
  const item = dutyFind(id);
  if (!item) return;
  try {
    if (item.status === "rejected") state.duty = await api.openDuty(id);
  } catch (err) {
    toast(err.message);
  }
  state.dutyModal = false;
  state.dutyPopCollapsed = true;
  const modal = document.getElementById("projectModal");
  const overlay = document.getElementById("overlay");
  if (modal) {
    modal.className = "modal";
    modal.innerHTML = "";
  }
  if (overlay) overlay.className = "overlay";
  if (item.kind === "branch" && item.projectId && item.branchId) {
    state.dutyOpenBranchId = item.branchId;
    await navigate({ name: "project", projectId: item.projectId });
    return;
  }
  if (item.taskId && item.projectId && item.branchId) {
    state.dutyOpenTaskId = item.taskId;
    await navigate({
      name: "project",
      projectId: item.projectId,
      tab: "tasks",
      branchId: item.branchId,
    });
    return;
  }
  if (item.projectId && item.branchId) {
    await navigate({
      name: "project",
      projectId: item.projectId,
      tab: "tasks",
      branchId: item.branchId,
    });
  }
}

function paintDutyChrome() {
  const n = state.duty?.dot || 0;
  const btn = document.getElementById("btnDuty");
  if (btn && !document.getElementById("dutyPop")) {
    /* 壳子会在下次整页渲染时带上 */
  }
  paintDutyPop();
  if (state.dutyModal) paintDutyModal();
  if (btn) btn.classList.toggle("has-duty", n > 0);
}

async function refreshDuties() {
  if (!state.user) return;
  try {
    const pack = await api.duties();
    const prev = new Set(state.dutySeenAlertIds || []);
    const ids = (pack.alerts || []).map((item) => item.id);
    if (ids.some((id) => !prev.has(id))) state.dutyPopCollapsed = false;
    state.dutySeenAlertIds = ids;
    state.duty = pack;
    state.dutyLoaded = true;
    paintDutyChrome();
  } catch {
    /* 未登录或刚切换页面 */
  }
}

function ensureDutyStream() {
  if (state.dutyStream || !state.user) return;
  const token = getToken();
  if (!token) return;
  const es = new EventSource(`/api/duties/stream?access_token=${encodeURIComponent(token)}`);
  es.onmessage = (ev) => {
    try {
      const data = JSON.parse(ev.data || "{}");
      if (data.type === "duty") refreshDuties();
    } catch {
      /* 心跳 */
    }
  };
  state.dutyStream = es;
}

function mountDutyShell() {
  const btn = document.getElementById("btnDuty");
  if (btn) btn.onclick = () => {
    state.dutyModal = true;
    state.dutyPopCollapsed = true;
    paintDutyModal();
    refreshDuties();
  };
  ensureDutyStream();
  if (!state.dutyLoaded) refreshDuties();
  else paintDutyPop();
}

function renderHome() {
  document.body.setAttribute("data-view", "home");
  const cards = state.projects
    .map((p, idx) => {
      const pulse = p.pulse || { label: "待开始", pill: "pill-pending" };
      return `
      <button class="project-card" type="button" data-enter="${esc(p.id)}">
        <div class="project-card-top">
          <span class="project-card-index">${String(idx + 1).padStart(2, "0")}</span>
          ${canManage() ? `<span class="project-card-edit" data-edit="${esc(p.id)}" title="编辑项目" role="button">✎</span>` : `<span></span>`}
        </div>
        <div>
          <h3>${esc(p.name)}</h3>
          <p class="project-card-summary">${esc(p.summary || "暂无简介，进入后用成长树管理目标与成本。")}</p>
        </div>
        <div class="project-card-foot">
          <span class="pill ${esc(pulse.pill)}">${esc(pulse.label)}</span>
          <span>${p.branchCount || 0} 枝 · ${p.taskCount || 0} 任务</span>
        </div>
      </button>`;
    })
    .join("");
  const canAdd = canManage() && state.projects.length < GRID_MAX;
  const add = canAdd
    ? `<button class="project-card project-card-add" type="button" id="btnAddProject">
         <span class="plus">+</span><strong>新建项目</strong>
       </button>`
    : "";

  app.innerHTML = `
    <div class="app">
      <header class="hero">
        <div class="hero-top">
          <div class="brand"><h1>项目列表</h1></div>
          <div class="hero-actions">
            ${state.assists.length ? `<span class="badge-assist">待我协助 ${state.assists.length}</span>` : ""}
            ${
              isSuper()
                ? `<button class="btn btn-ghost btn-sm" id="btnUsers" type="button" title="用户管理">用户管理</button>`
                : canManage()
                  ? `<button class="btn btn-ghost btn-sm" id="btnUsers" type="button" title="团队账号">${esc(state.user.displayName)}</button>`
                  : `<span class="btn btn-ghost btn-sm" style="cursor:default;opacity:.85">${esc(state.user.displayName)}</span>`
            }
            <button class="btn btn-ghost btn-sm" id="btnWork" type="button">工作计划</button>
            ${dutyButtonHtml()}
            <button class="btn btn-ghost btn-sm" id="btnAudit" type="button">个人中心</button>
            <button class="btn btn-ghost btn-sm" id="btnLogout" type="button">退出</button>
          </div>
        </div>
      </header>
      <section class="view-home active" aria-label="项目九宫格">
        <div class="project-grid" id="projectGrid">${cards}${add}</div>
      </section>
    </div>
    <div class="overlay" id="overlay"></div>
    <div class="modal" id="projectModal"></div>
    <div id="toast"></div>`;

  app.querySelectorAll("[data-enter]").forEach((btn) => {
    btn.onclick = (e) => {
      if (e.target.closest("[data-edit]")) return;
      enterProject(btn.getAttribute("data-enter"));
    };
  });
  app.querySelectorAll("[data-edit]").forEach((btn) => {
    btn.onclick = (e) => {
      e.stopPropagation();
      openProjectModal(btn.getAttribute("data-edit"));
    };
  });
  const addBtn = document.getElementById("btnAddProject");
  if (addBtn) addBtn.onclick = () => openProjectModal(null);
  document.getElementById("btnLogout").onclick = async () => {
    await api.logout();
    state.dutyStream?.close();
    state.dutyStream = null;
    state.dutyLoaded = false;
    state.duty = null;
    state.user = null;
    state.projects = [];
    state.users = [];
    state._metaLoaded = false;
    state.view = "auth";
    state.authMode = "login";
    history.replaceState({ name: "home" }, "", "/");
    render();
  };
  const btnUsers = document.getElementById("btnUsers");
  if (btnUsers) btnUsers.onclick = () => openUsersModal();
  document.getElementById("btnAudit").onclick = () => openAuditCenter();
  document.getElementById("btnWork").onclick = () => openWorkPlan();
  mountDutyShell();
  if (state.assists.length) {
    document.querySelector(".badge-assist").onclick = () => openAssistsModal();
  }
}

function openProjectModal(projectId) {
  const p = projectId ? state.projects.find((x) => x.id === projectId) : null;
  const modal = document.getElementById("projectModal");
  const overlay = document.getElementById("overlay");
  modal.innerHTML = `
    <h3>${p ? "编辑项目" : "新建项目"}</h3>
    <div class="field"><label>名称</label><input id="pmName" value="${esc(p?.name || "")}" /></div>
    <div class="field"><label>简介</label><textarea id="pmSummary">${esc(p?.summary || "")}</textarea></div>
    <div class="modal-actions">
      <button class="btn btn-ghost btn-sm" type="button" id="pmCancel">取消</button>
      <button class="btn btn-primary btn-sm" type="button" id="pmSave">保存</button>
    </div>`;
  modal.classList.add("open");
  overlay.classList.add("open");
  const close = () => {
    modal.classList.remove("open");
    overlay.classList.remove("open");
  };
  document.getElementById("pmCancel").onclick = close;
  overlay.onclick = close;
  document.getElementById("pmSave").onclick = async () => {
    const name = document.getElementById("pmName").value.trim();
    const summary = document.getElementById("pmSummary").value;
    if (!name) return toast("请填写名称");
    try {
      if (p) await api.patchProject(p.id, { name, summary });
      else await api.createProject({ name, summary });
      close();
      await enterHome();
      toast("已保存");
    } catch (e) {
      toast(e.message);
    }
  };
}

async function refreshUsers() {
  state.users = (await api.users()).users;
}

function openUsersModal(editId = null) {
  if (!canManage()) return toast("仅管理者可管理账号");
  const modal = document.getElementById("projectModal");
  const overlay = document.getElementById("overlay");
  const editing = editId ? state.users.find((u) => u.id === editId) : null;
  const roleOpts = isSuper()
    ? `<option value="member">成员</option><option value="manager">管理者</option><option value="superadmin">超管</option>`
    : `<option value="member">成员</option><option value="manager">管理者</option>`;

  modal.innerHTML = `
    <h3>用户管理</h3>
    <p>密码仅存不可逆哈希。超管可增删改查；新建账号首次登录须改密。</p>
    <div class="section-card user-list">
      ${
        state.users.length
          ? state.users
              .map(
                (u) => `<div class="user-row">
              <div class="user-row-main">
                <strong>${esc(u.displayName)}</strong>
                <span>${esc(u.username)}</span>
                <span class="pill pill-pending">${esc(roleLabel(u.role))}</span>
                ${u.mustChangePassword ? `<span class="pill pill-delayed">待改密</span>` : ""}
              </div>
              ${
                isSuper()
                  ? `<div class="user-row-actions">
                      <button class="btn btn-ghost btn-sm" type="button" data-edit-user="${esc(u.id)}">编辑</button>
                      <button class="btn btn-danger btn-sm" type="button" data-del-user="${esc(u.id)}" ${u.id === state.user.id ? "disabled" : ""}>删除</button>
                    </div>`
                  : ""
              }
            </div>`
              )
              .join("")
          : `<div class="empty" style="padding:24px">暂无用户</div>`
      }
    </div>
    <div class="section-card">
      <h4>${editing ? "编辑用户" : "新增用户"}</h4>
      <div class="grid-2">
        <div class="field"><label>用户名</label><input id="nuUser" value="${esc(editing?.username || "")}" ${editing ? "" : ""} /></div>
        <div class="field"><label>显示名</label><input id="nuName" value="${esc(editing?.displayName || "")}" /></div>
        <div class="field"><label>${editing ? "重置密码（留空不改）" : "初始密码"}</label><input id="nuPass" type="password" autocomplete="new-password" /></div>
        <div class="field"><label>角色</label>
          <select id="nuRole">${roleOpts}</select>
        </div>
      </div>
    </div>
    <div class="modal-actions">
      <button class="btn btn-ghost btn-sm" id="nuClose" type="button">关闭</button>
      ${editing ? `<button class="btn btn-ghost btn-sm" id="nuCancelEdit" type="button">取消编辑</button>` : ""}
      <button class="btn btn-primary btn-sm" id="nuSave" type="button">${editing ? "保存修改" : "新增用户"}</button>
    </div>`;
  modal.classList.add("open");
  overlay.classList.add("open");

  const roleSel = document.getElementById("nuRole");
  if (editing) roleSel.value = editing.role;
  else roleSel.value = "member";

  const close = () => {
    modal.classList.remove("open");
    overlay.classList.remove("open");
  };
  document.getElementById("nuClose").onclick = close;
  overlay.onclick = (e) => {
    if (e.target === overlay) close();
  };
  const cancelEdit = document.getElementById("nuCancelEdit");
  if (cancelEdit) cancelEdit.onclick = () => openUsersModal(null);

  document.getElementById("nuSave").onclick = async () => {
    const payload = {
      username: document.getElementById("nuUser").value.trim(),
      displayName: document.getElementById("nuName").value.trim(),
      role: document.getElementById("nuRole").value,
    };
    const pass = document.getElementById("nuPass").value;
    try {
      if (editing) {
        if (!isSuper()) return toast("仅超管可改用户");
        if (pass) payload.password = pass;
        await api.patchUser(editing.id, payload);
        toast("已保存");
      } else {
        if (!pass) return toast("请填写初始密码");
        payload.password = pass;
        await api.createUser(payload);
        toast("已新增");
      }
      await refreshUsers();
      openUsersModal(null);
    } catch (e) {
      toast(e.message);
    }
  };

  modal.querySelectorAll("[data-edit-user]").forEach((btn) => {
    btn.onclick = () => openUsersModal(btn.getAttribute("data-edit-user"));
  });
  modal.querySelectorAll("[data-del-user]").forEach((btn) => {
    btn.onclick = async () => {
      const uid = btn.getAttribute("data-del-user");
      const u = state.users.find((x) => x.id === uid);
      if (!u || !confirm(`确认删除用户「${u.displayName} / ${u.username}」？`)) return;
      try {
        await api.deleteUser(uid);
        toast("已删除");
        await refreshUsers();
        openUsersModal(null);
      } catch (e) {
        toast(e.message);
      }
    };
  });
}

function openAssistsModal() {
  const modal = document.getElementById("projectModal");
  const overlay = document.getElementById("overlay");
  modal.innerHTML = `
    <h3>待我协助</h3>
    ${
      state.assists.length
        ? state.assists
            .map(
              (a) => `<div class="section-card">
            <div>${esc(a.content)}</div>
            <div style="font-size:12px;color:var(--ink-soft)">截止 ${esc(a.dueDate || "—")}</div>
            <button class="btn btn-primary btn-sm" data-done-assist="${esc(a.id)}">标记完成</button>
          </div>`
            )
            .join("")
        : `<p>暂无待办协助</p>`
    }
    <div class="modal-actions"><button class="btn btn-ghost btn-sm" id="asClose">关闭</button></div>`;
  modal.classList.add("open");
  overlay.classList.add("open");
  document.getElementById("asClose").onclick = () => {
    modal.classList.remove("open");
    overlay.classList.remove("open");
  };
  modal.querySelectorAll("[data-done-assist]").forEach((btn) => {
    btn.onclick = async () => {
      await api.patchAssist(btn.getAttribute("data-done-assist"), { status: "done" });
      state.assists = (await api.myAssists()).assists;
      toast("已完成");
      openAssistsModal();
    };
  });
}

function flattenTree(nodes, depth = 0, acc = []) {
  for (const n of nodes || []) {
    acc.push({ ...n, depth });
    flattenTree(n.children, depth + 1, acc);
  }
  return acc;
}

function levelsFromTree(tree) {
  const levels = [];
  function walk(nodes, depth) {
    if (!nodes?.length) return;
    if (!levels[depth]) levels[depth] = [];
    for (const n of nodes) {
      levels[depth].push(n);
      walk(n.children, depth + 1);
    }
  }
  walk(tree, 0);
  return levels;
}

function renderProject() {
  document.body.setAttribute("data-view", "project");
  const assistBadge = state.assists.length
    ? `<span class="badge-assist">待我协助 ${state.assists.length}</span>`
    : "";
  app.innerHTML = `
    <div class="app">
      <header class="hero">
        <div class="hero-top">
          <div class="brand"><h1>${esc(state.project?.name || "项目")}</h1></div>
          <div class="hero-actions">
            ${assistBadge}
            <button class="btn btn-ghost btn-sm" id="btnWork" type="button">工作计划</button>
            ${dutyButtonHtml()}
            <button class="btn btn-ghost btn-sm" id="btnAudit" type="button">个人中心</button>
            <button class="btn btn-ghost only-project" id="btnBackHome" type="button">← 项目列表</button>
          </div>
        </div>
      </header>
      <div class="project-shell">
        <div class="project-toolbar">
          ${
            state.subview === "branchTasks"
              ? `<button class="btn btn-ghost btn-sm" id="btnBackTree" type="button">← 项目结构</button>
                 <button class="btn btn-primary btn-sm" id="btnNewTask" type="button">+ 新建任务</button>`
              : `<div class="subview-tabs">
                  <button class="chip active" data-sub="tree">项目结构</button>
                </div>`
          }
        </div>
        <div id="projectBody"></div>
      </div>
    </div>
    <div class="overlay" id="overlay"></div>
    <aside class="drawer" id="drawer" aria-hidden="true">
      <div class="drawer-head">
        <h2 id="drawerTitle">枝详情</h2>
        <button class="btn btn-ghost btn-sm" id="btnCloseDrawer" type="button">关闭</button>
      </div>
      <div class="drawer-body" id="drawerBody"></div>
      <div class="drawer-foot" id="drawerFoot"></div>
    </aside>
    <div class="modal" id="projectModal"></div>
    <div class="modal" id="nodeModal" aria-hidden="true"></div>
    <div id="toast"></div>`;

  document.getElementById("btnBackHome").onclick = () => enterHome();
  document.getElementById("btnAudit").onclick = () => openAuditCenter();
  document.getElementById("btnWork").onclick = () => openWorkPlan();
  mountDutyShell();
  const backTree = document.getElementById("btnBackTree");
  if (backTree) {
    backTree.onclick = () => {
      state.filterBranchId = null;
      state.subview = "tree";
      navigate({ name: "project", projectId: state.projectId }, { replace: true });
    };
  }
  app.querySelectorAll("[data-sub]").forEach((b) => {
    b.onclick = () => {
      state.filterBranchId = null;
      navigate({ name: "project", projectId: state.projectId });
    };
  });
  const newTask = document.getElementById("btnNewTask");
  if (newTask) newTask.onclick = () => openTaskDrawer(null);

  if (state.subview === "branchTasks") renderTimelineBody();
  else renderTreeBody();
}

async function createChildBranch(explicitParentId = null) {
  const roots = state.branches.filter((b) => !b.parentId);
  const parentId = explicitParentId || state.selectedBranchId || roots[0]?.id;
  if (!parentId) return toast("无根枝");
  hideTreeContextMenu();
  try {
    const { branch } = await api.createBranch(state.projectId, {
      parentId,
      title: "新枝",
      scenario: "",
    });
    const data = await api.branches(state.projectId);
    applyBranchPack(data);
    state.selectedBranchId = branch.id;
    render();
    openBranchDrawer(branch.id);
    toast("已记下，待超管确认后才算正式分支");
  } catch (e) {
    toast(e.message);
  }
}

async function createSiblingRoot() {
  hideTreeContextMenu();
  try {
    const { branch } = await api.createBranch(state.projectId, {
      parentId: null,
      title: "新根",
      scenario: "",
    });
    const data = await api.branches(state.projectId);
    applyBranchPack(data);
    state.selectedBranchId = branch.id;
    render();
    openBranchDrawer(branch.id);
    toast("已记下，待超管确认后才算正式分支");
  } catch (e) {
    toast(e.message);
  }
}

function hideTreeContextMenu() {
  document.getElementById("treeCtx")?.remove();
}

function showTreeContextMenu(x, y, branchId) {
  hideTreeContextMenu();
  hideNodeContextMenu();
  const branch = state.branches.find((b) => b.id === branchId);
  const isRoot = branch && !branch.parentId;
  const menu = document.createElement("div");
  menu.className = "tree-ctx";
  menu.id = "treeCtx";
  menu.style.left = `${Math.min(x, window.innerWidth - 200)}px`;
  menu.style.top = `${Math.min(y, window.innerHeight - 160)}px`;
  menu.innerHTML = `
    <button type="button" data-act="add">＋ 添加分支</button>
    ${isRoot ? `<button type="button" data-act="sibling">＋ 增加同级</button>` : ""}
    <button type="button" data-act="open">打开详情</button>
    <button type="button" data-act="tasks">本枝任务时间线</button>
  `;
  document.body.appendChild(menu);
  menu.querySelector('[data-act="add"]').onclick = () => createChildBranch(branchId);
  const siblingBtn = menu.querySelector('[data-act="sibling"]');
  if (siblingBtn) siblingBtn.onclick = () => createSiblingRoot();
  menu.querySelector('[data-act="open"]').onclick = () => {
    hideTreeContextMenu();
    openBranchDrawer(branchId);
  };
  menu.querySelector('[data-act="tasks"]').onclick = () => {
    hideTreeContextMenu();
    enterBranchTasks(branchId);
  };
  const closer = (ev) => {
    if (!menu.contains(ev.target)) {
      hideTreeContextMenu();
      document.removeEventListener("mousedown", closer, true);
    }
  };
  setTimeout(() => document.addEventListener("mousedown", closer, true), 0);
}

let ignoreNextTreeClick = false;
let relDraft = null;

function branchTitleOf(id) {
  return state.branches.find((b) => b.id === id)?.title || "未命名";
}

function siblingNodes(el) {
  const parentId = el.getAttribute("data-parent") || "";
  const level = el.closest(".tree-level");
  if (!level) return [el];
  return [...level.querySelectorAll("[data-branch]")].filter(
    (n) => (n.getAttribute("data-parent") || "") === parentId
  );
}

function readOffsetX(el) {
  return Number(el.dataset.offsetX || 0) || 0;
}

function applyOffsetX(el, x) {
  const v = Math.round(x);
  el.dataset.offsetX = String(v);
  el.style.transform = v ? `translateX(${v}px)` : "";
}

function snapshotSiblingBases(el) {
  return siblingNodes(el).map((n) => {
    const offset = readOffsetX(n);
    const r = n.getBoundingClientRect();
    return {
      el: n,
      offset,
      baseLeft: r.left - offset,
      width: r.width,
    };
  });
}

/** 自由平移：可左右滑动；与同级卡片保持间距，不覆盖 */
function clampOffsetNoOverlap(el, proposed, snapshots, gap = 20) {
  const me = snapshots.find((s) => s.el === el);
  if (!me) return proposed;
  const forbidden = snapshots
    .filter((s) => s.el !== el)
    .map((s) => {
      const oLeft = s.baseLeft + s.offset;
      const oRight = oLeft + s.width;
      return {
        lo: oLeft - gap - me.width - me.baseLeft,
        hi: oRight + gap - me.baseLeft,
      };
    });
  const inside = (x) => forbidden.some((f) => x > f.lo && x < f.hi);
  if (!inside(proposed)) return proposed;
  let best = null;
  let bestDist = Infinity;
  for (const f of forbidden) {
    for (const cand of [f.lo, f.hi]) {
      if (inside(cand)) continue;
      const dist = Math.abs(cand - proposed);
      if (dist < bestDist) {
        bestDist = dist;
        best = cand;
      }
    }
  }
  return best == null ? proposed : best;
}

async function commitOffsetX(el, x) {
  const id = el.getAttribute("data-branch");
  try {
    const { branch } = await api.patchBranch(id, { offsetX: x });
    const row = state.branches.find((b) => b.id === id);
    if (row) row.offsetX = branch.offsetX;
    const walk = (nodes) => {
      for (const n of nodes || []) {
        if (n.id === id) n.offsetX = branch.offsetX;
        walk(n.children);
      }
    };
    walk(state.tree);
  } catch (e) {
    toast(e.message);
    renderTreeBody();
  }
}

function linksBetween(fromId, toId) {
  return (state.links || []).filter((l) => l.fromId === fromId && l.toId === toId);
}

function pairEdgeKey(fromId, toId) {
  return `${fromId}::${toId}`;
}

function setRelationOverlay(on) {
  const overlay = document.getElementById("overlay");
  if (!overlay) return;
  if (on) {
    overlay.classList.add("open", "overlay-clear");
    return;
  }
  overlay.classList.remove("overlay-clear");
  if (!document.getElementById("drawer")?.classList.contains("open")) overlay.classList.remove("open");
}

function closeRelationModal() {
  const modal = document.getElementById("projectModal");
  if (!modal) return;
  modal.classList.remove("open", "reject-modal", "rel-board", "rel-mind-modal");
  modal.innerHTML = "";
  setRelationOverlay(false);
}

/** 轻量表单：只负责新建 / 解除场景；浏览与接口都在二级脑图弹窗 */
function openRelationModal({ mode, fromId, toId, link, onDone, onCancel }) {
  const modal = document.getElementById("projectModal");
  const overlay = document.getElementById("overlay");
  if (!modal || !overlay) return;
  const creating = mode === "add";
  const from = creating ? fromId : link.fromId;
  const to = creating ? toId : link.toId;
  modal.classList.add("reject-modal");
  modal.classList.remove("rel-board", "rel-mind-modal");
  modal.innerHTML = `
    <h3>${creating ? "建立关联场景" : "解除场景"}</h3>
    <p>${esc(branchTitleOf(from))} → ${esc(branchTitleOf(to))}</p>
    ${
      creating
        ? `<p class="hint">两模块之间只画一根线。建好场景后回到关系弹窗，继续挂场景与接口。</p>`
        : `<p class="hint">当前场景：${esc(link.title || link.relation)}<br />建立原因：${esc(link.reason)}</p>`
    }
    ${creating ? `<div class="field"><label>场景名</label><input id="scTitle" placeholder="例如：下单锁库" /></div>` : ""}
    <div class="field"><label>${creating ? "业务关系" : "解除时的业务关系"}</label><textarea id="relText" rows="3" placeholder="写清楚业务关系"></textarea></div>
    <div class="reject-count" id="relCount">0 / 8</div>
    <div class="field"><label>${creating ? "原因" : "解除原因"}</label><textarea id="whyText" rows="3" placeholder="为什么现在要建立或解除"></textarea></div>
    <div class="reject-count" id="whyCount">0 / 8</div>
    <div class="modal-actions">
      <button class="btn btn-ghost btn-sm" type="button" id="relCancel">取消</button>
      <button class="btn btn-primary btn-sm" type="button" id="relOk" disabled>${creating ? "确认建立" : "确认解除"}</button>
    </div>`;
  modal.classList.add("open");
  setRelationOverlay(true);
  const relInput = document.getElementById("relText");
  const whyInput = document.getElementById("whyText");
  const relCount = document.getElementById("relCount");
  const whyCount = document.getElementById("whyCount");
  const ok = document.getElementById("relOk");
  const close = () => {
    modal.classList.remove("open", "reject-modal", "rel-board", "rel-mind-modal");
    modal.innerHTML = "";
    setRelationOverlay(false);
  };
  const sync = () => {
    const nr = relInput.value.trim().length;
    const nw = whyInput.value.trim().length;
    relCount.textContent = nr >= 8 ? `${nr} 字` : `${nr} / 8`;
    whyCount.textContent = nw >= 8 ? `${nw} 字` : `${nw} / 8`;
    relCount.classList.toggle("ok", nr >= 8);
    whyCount.classList.toggle("ok", nw >= 8);
    ok.disabled = nr < 8 || nw < 8;
  };
  relInput.oninput = sync;
  whyInput.oninput = sync;
  sync();
  relInput.focus();
  const cancel = () => {
    close();
    if (typeof onCancel === "function") onCancel();
  };
  document.getElementById("relCancel").onclick = cancel;
  overlay.onclick = (e) => {
    if (e.target === overlay) cancel();
  };
  ok.onclick = async () => {
    const relation = relInput.value.trim();
    const reason = whyInput.value.trim();
    if (relation.length < 8 || reason.length < 8) return;
    ok.disabled = true;
    try {
      if (creating) {
        const title = document.getElementById("scTitle")?.value.trim() || "";
        const pack = await api.createBranchLink(state.projectId, { fromId: from, toId: to, title, relation, reason });
        state.links = pack.links || [];
        close();
        toast("场景已建立");
        drawTreeLinks();
        openRelationMindMap(from, to, pack.link?.id);
      } else {
        const pack = await api.removeBranchLink(link.id, { relation, reason });
        state.links = pack.links || [];
        close();
        toast("场景已解除");
        drawTreeLinks();
        if (typeof onDone === "function") onDone();
        else if (linksBetween(from, to).length) openRelationMindMap(from, to);
      }
    } catch (e) {
      ok.disabled = false;
      toast(e.message);
    }
  };
}

function openRelationMindMap(fromId, toId, focusSceneId = null) {
  const modal = document.getElementById("projectModal");
  const overlay = document.getElementById("overlay");
  if (!modal || !overlay) return;
  document.getElementById("relMind")?.remove();
  let selectedId = focusSceneId || linksBetween(fromId, toId)[0]?.id || null;

  const closeMind = () => {
    closeRelationModal();
    drawTreeLinks();
  };

  const bindSceneScroll = () => {
    const scroller = document.getElementById("rmScenes");
    const up = document.getElementById("rmScrollUp");
    const down = document.getElementById("rmScrollDown");
    if (!scroller || !up || !down) return;
    const cards = [...scroller.querySelectorAll(".rm-scene")];
    if (cards.length > 3) {
      const h = cards[0].offsetHeight;
      const gap = 10;
      scroller.style.maxHeight = `${Math.round(h * 3 + gap * 2 + h * 0.42)}px`;
    } else {
      scroller.style.maxHeight = "";
    }
    const step = () => {
      const card = scroller.querySelector(".rm-scene");
      return card ? (card.getBoundingClientRect().height + 10) * 2 : 160;
    };
    const sync = () => {
      const overflow = scroller.scrollHeight > scroller.clientHeight + 4;
      up.hidden = !overflow || scroller.scrollTop <= 2;
      down.hidden = !overflow || scroller.scrollTop + scroller.clientHeight >= scroller.scrollHeight - 4;
    };
    up.onclick = (e) => {
      e.stopPropagation();
      scroller.scrollBy({ top: -step(), behavior: "smooth" });
    };
    down.onclick = (e) => {
      e.stopPropagation();
      scroller.scrollBy({ top: step(), behavior: "smooth" });
    };
    scroller.onscroll = sync;
    requestAnimationFrame(sync);
  };

  const paint = () => {
    const scenes = linksBetween(fromId, toId);
    if (selectedId && !scenes.some((s) => s.id === selectedId)) {
      selectedId = scenes[0]?.id || null;
    }
    const selected = scenes.find((s) => s.id === selectedId) || null;
    modal.classList.remove("reject-modal", "rel-board");
    modal.classList.add("open", "rel-mind-modal");
    setRelationOverlay(true);
    overlay.onclick = (e) => {
      if (e.target === overlay) closeMind();
    };
    modal.innerHTML = `
      <div class="rel-mind-head">
        <button class="btn btn-ghost btn-sm" type="button" id="rmBack">← 返回项目结构</button>
        <div>
          <h3>关系脑图</h3>
          <p>${esc(branchTitleOf(fromId))} ↔ ${esc(branchTitleOf(toId))} · ${scenes.length} 个场景</p>
        </div>
        <button class="btn btn-primary btn-sm" type="button" id="rmAddScene">＋ 场景</button>
      </div>
      <div class="rel-mind-stage">
        <div class="rm-mod">${esc(branchTitleOf(fromId))}</div>
        <div class="rm-spine" aria-hidden="true"></div>
        <div class="rm-scene-col">
          <button type="button" class="rm-scroll rm-scroll-up" id="rmScrollUp" hidden aria-label="向上两格">⌃</button>
          <div class="rm-scenes" id="rmScenes">
            ${
              scenes.length
                ? scenes
                    .map((s) => {
                      const n = (s.interfaces || []).length;
                      return `<button type="button" class="rm-scene ${s.id === selectedId ? "active" : ""}" data-scene="${esc(s.id)}">
                        <strong>${esc(s.title || s.relation)}</strong>
                        <span>${n ? `${n} 个接口` : "待挂接口"}</span>
                      </button>`;
                    })
                    .join("")
                : `<div class="hint">还没有场景，点右上角加一个。</div>`
            }
          </div>
          <button type="button" class="rm-scroll rm-scroll-down" id="rmScrollDown" hidden aria-label="向下两格">⌄</button>
        </div>
        <div class="rm-mod">${esc(branchTitleOf(toId))}</div>
      </div>
      <div id="rmAddBox" class="rm-add" hidden>
        <div class="rm-add-title">新增场景</div>
        <div class="field"><label>场景名</label><input id="rmAddTitle" placeholder="例如：下单锁库" /></div>
        <div class="rm-add-grid">
          <div class="field">
            <label>业务关系</label>
            <textarea id="rmAddRel" rows="3" placeholder="这两个模块在业务上是什么关系"></textarea>
            <div class="reject-count" id="rmAddRelCount">0 / 8</div>
          </div>
          <div class="field">
            <label>原因</label>
            <textarea id="rmAddWhy" rows="3" placeholder="为什么现在要建立这条场景"></textarea>
            <div class="reject-count" id="rmAddWhyCount">0 / 8</div>
          </div>
        </div>
        <div class="rm-add-actions">
          <button class="btn btn-ghost btn-sm" type="button" id="rmAddCancel">取消</button>
          <button class="btn btn-primary btn-sm" type="button" id="rmAddOk" disabled>确认新增</button>
        </div>
      </div>
      <div class="rm-detail" id="rmDetail"></div>`;
    document.getElementById("rmBack").onclick = closeMind;
    const addBox = document.getElementById("rmAddBox");
    const addTitle = document.getElementById("rmAddTitle");
    const addRel = document.getElementById("rmAddRel");
    const addWhy = document.getElementById("rmAddWhy");
    const addRelCount = document.getElementById("rmAddRelCount");
    const addWhyCount = document.getElementById("rmAddWhyCount");
    const addOk = document.getElementById("rmAddOk");
    const syncAdd = () => {
      const nr = addRel.value.trim().length;
      const nw = addWhy.value.trim().length;
      addRelCount.textContent = nr >= 8 ? `${nr} 字` : `${nr} / 8`;
      addWhyCount.textContent = nw >= 8 ? `${nw} 字` : `${nw} / 8`;
      addRelCount.classList.toggle("ok", nr >= 8);
      addWhyCount.classList.toggle("ok", nw >= 8);
      addOk.disabled = nr < 8 || nw < 8;
    };
    const hideAdd = () => {
      addBox.hidden = true;
      addTitle.value = "";
      addRel.value = "";
      addWhy.value = "";
      syncAdd();
    };
    document.getElementById("rmAddScene").onclick = () => {
      addBox.hidden = false;
      addBox.scrollIntoView({ block: "nearest", behavior: "smooth" });
      addTitle.focus();
    };
    document.getElementById("rmAddCancel").onclick = hideAdd;
    addRel.oninput = syncAdd;
    addWhy.oninput = syncAdd;
    addOk.onclick = async () => {
      const relation = addRel.value.trim();
      const reason = addWhy.value.trim();
      if (relation.length < 8 || reason.length < 8) return;
      addOk.disabled = true;
      try {
        const pack = await api.createBranchLink(state.projectId, {
          fromId,
          toId,
          title: addTitle.value.trim(),
          relation,
          reason,
        });
        state.links = pack.links || [];
        toast("场景已新增");
        drawTreeLinks();
        selectedId = pack.link?.id || selectedId;
        paint();
      } catch (e) {
        addOk.disabled = false;
        toast(e.message);
      }
    };
    modal.querySelectorAll("[data-scene]").forEach((btn) => {
      btn.onclick = () => {
        selectedId = btn.getAttribute("data-scene");
        paint();
      };
    });
    bindSceneScroll();
    paintDetail(selected);
  };

  const paintDetail = (selected) => {
    const box = document.getElementById("rmDetail");
    if (!box) return;
    if (!selected) {
      box.innerHTML = `<div class="hint">点中间的场景节点，查看关联描述与接口。</div>`;
      return;
    }
    const ifaces = selected.interfaces || [];
    box.innerHTML = `
      <div class="rm-detail-head">
        <div>
          <h4>${esc(selected.title || "场景")}</h4>
          <p>业务关系：${esc(selected.relation)}</p>
          <p>原因：${esc(selected.reason)}</p>
        </div>
        <button class="btn btn-danger btn-sm" type="button" id="rmRemoveScene">解除此场景</button>
      </div>
      <div id="rmRemoveBox" class="rm-remove" hidden>
        <div class="rm-remove-title">解除「${esc(selected.title || "场景")}」</div>
        <div class="rm-remove-grid">
          <div class="field">
            <label>解除时的业务关系</label>
            <textarea id="rmRelText" rows="3" placeholder="写清解除时的业务判断"></textarea>
            <div class="reject-count" id="rmRelCount">0 / 8</div>
          </div>
          <div class="field">
            <label>解除原因</label>
            <textarea id="rmWhyText" rows="3" placeholder="为什么现在解除"></textarea>
            <div class="reject-count" id="rmWhyCount">0 / 8</div>
          </div>
        </div>
        <div class="rm-remove-actions">
          <button class="btn btn-ghost btn-sm" type="button" id="rmRemoveCancel">取消</button>
          <button class="btn btn-sm rm-remove-ok" type="button" id="rmRemoveOk" disabled>确认解除</button>
        </div>
      </div>
      <div class="rel-iface-block">
        <h4>对应接口 <span class="rel-iface-count">${ifaces.length}</span></h4>
        <div class="rel-iface-list">
          ${
            ifaces.length
              ? ifaces
                  .map(
                    (f) => `<div class="rel-iface-row">
                      <div class="rel-iface-main"><strong>${esc(f.apiKey)}</strong><span>${esc(f.note)}</span></div>
                      <button class="btn btn-ghost btn-sm" type="button" data-del-iface="${esc(f.id)}">删</button>
                    </div>`
                  )
                  .join("")
              : `<div class="hint">本场景还没有接口。</div>`
          }
        </div>
        <div class="rel-iface-add">
          <div class="field"><label>接口标识</label><input id="ifaceKey" placeholder="例如 POST /stock/lock" /></div>
          <div class="field"><label>接口注释（必填）</label><textarea id="ifaceNote" rows="2" placeholder="这个接口在本场景里干什么、为何需要"></textarea></div>
          <div class="reject-count" id="ifaceCount">0 / 8</div>
          <button class="btn btn-primary btn-sm" type="button" id="ifaceAdd" disabled>添加接口</button>
        </div>
      </div>`;
    const removeBtn = document.getElementById("rmRemoveScene");
    const removeBox = document.getElementById("rmRemoveBox");
    const relInput = document.getElementById("rmRelText");
    const whyInput = document.getElementById("rmWhyText");
    const relCount = document.getElementById("rmRelCount");
    const whyCount = document.getElementById("rmWhyCount");
    const removeOk = document.getElementById("rmRemoveOk");
    const syncRemove = () => {
      const nr = relInput.value.trim().length;
      const nw = whyInput.value.trim().length;
      relCount.textContent = nr >= 8 ? `${nr} 字` : `${nr} / 8`;
      whyCount.textContent = nw >= 8 ? `${nw} 字` : `${nw} / 8`;
      relCount.classList.toggle("ok", nr >= 8);
      whyCount.classList.toggle("ok", nw >= 8);
      removeOk.disabled = nr < 8 || nw < 8;
    };
    removeBtn.onclick = () => {
      removeBox.hidden = false;
      removeBtn.hidden = true;
      removeBox.scrollIntoView({ block: "nearest", behavior: "smooth" });
      relInput.focus();
    };
    document.getElementById("rmRemoveCancel").onclick = () => {
      removeBox.hidden = true;
      removeBtn.hidden = false;
      relInput.value = "";
      whyInput.value = "";
      syncRemove();
    };
    relInput.oninput = syncRemove;
    whyInput.oninput = syncRemove;
    removeOk.onclick = async () => {
      const relation = relInput.value.trim();
      const reason = whyInput.value.trim();
      if (relation.length < 8 || reason.length < 8) return;
      removeOk.disabled = true;
      try {
        const pack = await api.removeBranchLink(selected.id, { relation, reason });
        state.links = pack.links || [];
        toast("场景已解除");
        drawTreeLinks();
        selectedId = linksBetween(fromId, toId)[0]?.id || null;
        paint();
      } catch (e) {
        removeOk.disabled = false;
        toast(e.message);
      }
    };
    const keyInput = document.getElementById("ifaceKey");
    const noteInput = document.getElementById("ifaceNote");
    const noteCount = document.getElementById("ifaceCount");
    const addBtn = document.getElementById("ifaceAdd");
    const syncIface = () => {
      const n = noteInput.value.trim().length;
      noteCount.textContent = n >= 8 ? `${n} 字` : `${n} / 8`;
      noteCount.classList.toggle("ok", n >= 8);
      addBtn.disabled = !keyInput.value.trim() || n < 8;
    };
    keyInput.oninput = syncIface;
    noteInput.oninput = syncIface;
    syncIface();
    addBtn.onclick = async () => {
      const apiKey = keyInput.value.trim();
      const note = noteInput.value.trim();
      if (!apiKey || note.length < 8) return;
      addBtn.disabled = true;
      try {
        const pack = await api.addBranchLinkInterface(selected.id, { apiKey, note });
        state.links = pack.links || [];
        toast("接口已添加");
        selectedId = selected.id;
        paint();
      } catch (e) {
        addBtn.disabled = false;
        toast(e.message);
      }
    };
    box.querySelectorAll("[data-del-iface]").forEach((btn) => {
      btn.onclick = async () => {
        try {
          const pack = await api.deleteBranchLinkInterface(selected.id, btn.getAttribute("data-del-iface"));
          state.links = pack.links || [];
          toast("接口已删除");
          selectedId = selected.id;
          paint();
        } catch (e) {
          toast(e.message);
        }
      };
    });
  };

  paint();
}

function drawTreeLinks() {
  const layout = document.querySelector(".tree-layout");
  const svg = document.getElementById("treeLinks");
  if (!layout || !svg) return;
  const lr = layout.getBoundingClientRect();
  svg.setAttribute("viewBox", `0 0 ${lr.width} ${lr.height}`);
  svg.setAttribute("width", String(lr.width));
  svg.setAttribute("height", String(lr.height));
  let hands = document.getElementById("relHands");
  if (!hands) {
    hands = document.createElement("div");
    hands.id = "relHands";
    hands.className = "rel-hands";
    layout.appendChild(hands);
  }
  const byId = new Map();
  layout.querySelectorAll("[data-branch]").forEach((el) => {
    byId.set(el.getAttribute("data-branch"), el);
  });
  const sidePoint = (el, side) => {
    const r = el.getBoundingClientRect();
    return {
      x: (side === "right" ? r.right : r.left) - lr.left,
      y: r.top + r.height / 2 - lr.top,
    };
  };
  const parts = [
    `<defs><marker id="relArrow" markerWidth="12" markerHeight="12" refX="10.2" refY="6" orient="auto" markerUnits="userSpaceOnUse"><path d="M1.5 1.6 L10 6 L1.5 10.4" fill="none" stroke="#c45c26" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"></path></marker></defs>`,
  ];
  for (const b of state.branches) {
    if (!b.parentId) continue;
    const child = byId.get(b.id);
    const parent = byId.get(b.parentId);
    if (!child || !parent) continue;
    const cr = child.getBoundingClientRect();
    const pr = parent.getBoundingClientRect();
    const x1 = pr.left + pr.width / 2 - lr.left;
    const y1 = pr.top - lr.top;
    const x2 = cr.left + cr.width / 2 - lr.left;
    const y2 = cr.bottom - lr.top;
    const midY = (y1 + y2) / 2;
    parts.push(
      `<path class="tree-edge" d="M ${x1.toFixed(1)} ${y1.toFixed(1)} C ${x1.toFixed(1)} ${midY.toFixed(1)}, ${x2.toFixed(1)} ${midY.toFixed(1)}, ${x2.toFixed(1)} ${y2.toFixed(1)}" />`
    );
  }
  const pairMap = new Map();
  for (const link of state.links || []) {
    const key = pairEdgeKey(link.fromId, link.toId);
    if (!pairMap.has(key)) pairMap.set(key, link);
  }
  const handHtml = [];
  for (const link of pairMap.values()) {
    const from = byId.get(link.fromId);
    const to = byId.get(link.toId);
    if (!from || !to) continue;
    const fr = from.getBoundingClientRect();
    const tr = to.getBoundingClientRect();
    const toRight = tr.left + tr.width / 2 >= fr.left + fr.width / 2;
    const a = sidePoint(from, toRight ? "right" : "left");
    const b = sidePoint(to, toRight ? "left" : "right");
    const dx = Math.max(36, Math.abs(b.x - a.x) * 0.45);
    const c1x = a.x + (toRight ? dx : -dx);
    const c2x = b.x + (toRight ? -dx : dx);
    const d = `M ${a.x.toFixed(1)} ${a.y.toFixed(1)} C ${c1x.toFixed(1)} ${a.y.toFixed(1)}, ${c2x.toFixed(1)} ${b.y.toFixed(1)}, ${b.x.toFixed(1)} ${b.y.toFixed(1)}`;
    const mx = (a.x + b.x) / 2;
    const my = (a.y + b.y) / 2;
    parts.push(`<path class="rel-edge" d="${d}" marker-end="url(#relArrow)" />`);
    handHtml.push(
      `<button type="button" class="rel-hand" style="left:${mx.toFixed(1)}px;top:${my.toFixed(1)}px" data-from="${esc(link.fromId)}" data-to="${esc(link.toId)}" title="打开关系脑图" aria-label="打开关系脑图"><span class="rel-hand-mark"></span></button>`
    );
  }
  if (relDraft) {
    const from = byId.get(relDraft.fromId);
    if (from) {
      const r = from.getBoundingClientRect();
      const x1 = r.left + r.width / 2 - lr.left;
      const y1 = r.top + r.height / 2 - lr.top;
      parts.push(
        `<path class="rel-draft" d="M ${x1.toFixed(1)} ${y1.toFixed(1)} L ${relDraft.x.toFixed(1)} ${relDraft.y.toFixed(1)}" />`
      );
    }
  }
  svg.innerHTML = parts.join("");
  hands.innerHTML = handHtml.join("");
  hands.querySelectorAll(".rel-hand").forEach((btn) => {
    btn.onclick = (e) => {
      e.stopPropagation();
      openRelationMindMap(btn.getAttribute("data-from"), btn.getAttribute("data-to"));
    };
  });
}

function enterBranchTasks(branchId) {
  const branch = state.branches.find((b) => b.id === branchId);
  if (branch && branch.status !== "approved") {
    toast("超管确认后，这个分支才算正式新增，才能排任务");
    return;
  }
  state.filterBranchId = branchId;
  state.selectedBranchId = branchId;
  state.subview = "branchTasks";
  navigate({ name: "project", projectId: state.projectId, tab: "tasks", branchId });
}

function bindTreeNodeEvents(rootEl) {
  rootEl.querySelectorAll("[data-branch]").forEach((el) => {
    const branchId = el.getAttribute("data-branch");
    el.onclick = () => {
      if (ignoreNextTreeClick) {
        ignoreNextTreeClick = false;
        return;
      }
      if (el._clickWait) {
        clearTimeout(el._clickWait);
        el._clickWait = null;
        enterBranchTasks(branchId);
        return;
      }
      el._clickWait = setTimeout(() => {
        el._clickWait = null;
        openBranchDrawer(branchId);
      }, 240);
    };
    el.ondblclick = (e) => {
      e.preventDefault();
    };
    el.oncontextmenu = (e) => {
      e.preventDefault();
      if (el._clickWait) {
        clearTimeout(el._clickWait);
        el._clickWait = null;
      }
      showTreeContextMenu(e.clientX, e.clientY, branchId);
    };
    el.onpointerdown = (e) => {
      if (e.button !== 0 || e.target.closest(".rel-handle")) return;
      const startX = e.clientX;
      const startY = e.clientY;
      const startOffset = readOffsetX(el);
      let mode = "pending";
      let pointerId = e.pointerId;
      let snapshots = null;
      let lastOffset = startOffset;
      const move = (ev) => {
        if (ev.pointerId !== pointerId) return;
        const dx = ev.clientX - startX;
        const dy = ev.clientY - startY;
        if (mode === "pending") {
          if (Math.abs(dx) < 5 && Math.abs(dy) < 5) return;
          if (Math.abs(dx) < 5 || Math.abs(dx) < Math.abs(dy) * 0.55) {
            mode = "ignore";
            return;
          }
          mode = "pan";
          ignoreNextTreeClick = true;
          if (el._clickWait) {
            clearTimeout(el._clickWait);
            el._clickWait = null;
          }
          snapshots = snapshotSiblingBases(el);
          el.classList.add("is-dragging");
          try {
            el.setPointerCapture(pointerId);
          } catch {
            /* ignore */
          }
        }
        if (mode !== "pan") return;
        ev.preventDefault();
        lastOffset = clampOffsetNoOverlap(el, startOffset + dx, snapshots);
        applyOffsetX(el, lastOffset);
        drawTreeLinks();
      };
      const up = (ev) => {
        if (ev.pointerId !== pointerId) return;
        el.removeEventListener("pointermove", move);
        el.removeEventListener("pointerup", up);
        el.removeEventListener("pointercancel", up);
        el.classList.remove("is-dragging");
        try {
          if (el.hasPointerCapture?.(pointerId)) el.releasePointerCapture(pointerId);
        } catch {
          /* ignore */
        }
        if (mode === "pan") {
          ignoreNextTreeClick = true;
          commitOffsetX(el, lastOffset);
        }
      };
      el.addEventListener("pointermove", move);
      el.addEventListener("pointerup", up);
      el.addEventListener("pointercancel", up);
    };
    const handle = el.querySelector(".rel-handle");
    if (handle) {
      handle.onpointerdown = (e) => {
        if (e.button !== 0) return;
        e.stopPropagation();
        e.preventDefault();
        ignoreNextTreeClick = true;
        if (el._clickWait) {
          clearTimeout(el._clickWait);
          el._clickWait = null;
        }
        const move = (ev) => {
          const layout = document.querySelector(".tree-layout");
          if (!layout) return;
          const box = layout.getBoundingClientRect();
          const hit = document.elementFromPoint(ev.clientX, ev.clientY);
          const node = hit?.closest?.("[data-branch]");
          const targetId =
            node && node.getAttribute("data-branch") !== branchId ? node.getAttribute("data-branch") : "";
          layout.querySelectorAll(".rel-target").forEach((n) => n.classList.remove("rel-target"));
          if (targetId) node.classList.add("rel-target");
          relDraft = {
            fromId: branchId,
            x: ev.clientX - box.left,
            y: ev.clientY - box.top,
            targetId,
          };
          drawTreeLinks();
        };
        const up = () => {
          window.removeEventListener("pointermove", move);
          window.removeEventListener("pointerup", up);
          const targetId = relDraft?.targetId || "";
          relDraft = null;
          document.querySelectorAll(".rel-target").forEach((n) => n.classList.remove("rel-target"));
          drawTreeLinks();
          ignoreNextTreeClick = true;
          if (targetId) openRelationModal({ mode: "add", fromId: branchId, toId: targetId });
        };
        window.addEventListener("pointermove", move);
        window.addEventListener("pointerup", up);
      };
    }
  });
  requestAnimationFrame(() => {
    drawTreeLinks();
    requestAnimationFrame(drawTreeLinks);
  });
  const canvas = rootEl.querySelector(".tree-canvas");
  if (canvas && !canvas._linkBound) {
    canvas._linkBound = true;
    canvas.addEventListener("scroll", () => drawTreeLinks(), { passive: true });
  }
  if (!window._treeLinkResizeBound) {
    window._treeLinkResizeBound = true;
    window.addEventListener("resize", () => drawTreeLinks());
  }
}

function structureSubTabs() {
  return `
    <div class="structure-subtabs" role="tablist" aria-label="项目结构二级">
      <button type="button" class="${state.mode === "full" ? "active" : ""}" data-mode="full">项目结构</button>
      <button type="button" class="${state.mode === "skeleton" ? "active" : ""}" data-mode="skeleton">团队权重结构</button>
      <button type="button" class="${state.mode === "pool" ? "active" : ""}" data-mode="pool">建议池</button>
    </div>`;
}

function bindStructureTabs(root) {
  root.querySelectorAll("[data-mode]").forEach((b) => {
    b.onclick = () => {
      const next = b.getAttribute("data-mode");
      if (next !== "skeleton") state.weightPersonId = null;
      state.mode = next;
      renderTreeBody();
    };
  });
}

function openRejectReasonModal(suggestionId, body) {
  const modal = document.getElementById("projectModal");
  const overlay = document.getElementById("overlay");
  if (!modal || !overlay) return;
  modal.classList.add("reject-modal");
  modal.innerHTML = `
    <h3>拒绝理由</h3>
    <p>至少 8 个字。提交后由发起人确认，才算拒绝结案。</p>
    <div class="field">
      <label>理由</label>
      <textarea id="rejectReason" rows="4" placeholder="写清楚为什么不采纳"></textarea>
    </div>
    <div class="reject-count" id="rejectCount">0 / 8</div>
    <div class="modal-actions">
      <button class="btn btn-ghost btn-sm" type="button" id="rejectCancel">取消</button>
      <button class="btn btn-primary btn-sm" type="button" id="rejectOk" disabled>确认拒绝</button>
    </div>`;
  modal.classList.add("open");
  overlay.classList.add("open");
  const input = document.getElementById("rejectReason");
  const count = document.getElementById("rejectCount");
  const ok = document.getElementById("rejectOk");
  const close = () => {
    modal.classList.remove("open", "reject-modal");
    overlay.classList.remove("open");
    modal.innerHTML = "";
  };
  const sync = () => {
    const n = input.value.trim().length;
    count.textContent = n >= 8 ? `${n} 字` : `${n} / 8`;
    count.classList.toggle("ok", n >= 8);
    ok.disabled = n < 8;
  };
  input.oninput = sync;
  input.focus();
  document.getElementById("rejectCancel").onclick = close;
  overlay.onclick = (e) => {
    if (e.target === overlay) close();
  };
  ok.onclick = async () => {
    const reason = input.value.trim();
    if (reason.length < 8) return;
    ok.disabled = true;
    try {
      await api.rejectSuggestion(suggestionId, reason);
      close();
      toast("已拒绝，待发起人确认理由");
      renderSuggestionPool(body);
    } catch (e) {
      ok.disabled = false;
      toast(e.message);
    }
  };
}

function suggestionStatusLabel(s) {
  return {
    pending: "待定",
    reject_pending: "拒绝待确认",
    rejected: "拒绝",
    adopted: "采纳",
  }[s] || s;
}

async function renderSuggestionPool(body) {
  body.innerHTML = `
    <div class="tree-canvas weight-canvas">
      ${structureSubTabs()}
      <div class="weight-loading">加载建议…</div>
    </div>`;
  body.querySelectorAll("[data-mode]").forEach((b) => {
    b.onclick = () => {
      state.mode = b.getAttribute("data-mode");
      renderTreeBody();
    };
  });
  let pack = { suggestions: [], adoptPoints: 2 };
  try {
    pack = await api.suggestions(state.projectId);
  } catch (e) {
    toast(e.message);
  }
  const list = pack.suggestions || [];
  body.innerHTML = `
    <div class="tree-canvas weight-canvas">
      ${structureSubTabs()}
      <section class="weight-card suggest-compose">
        <h3>提出建议</h3>
        <div class="field">
          <label>针对本项目的建议（存档）</label>
          <textarea id="sugContent" rows="3" placeholder="写清楚问题与建议"></textarea>
        </div>
        <div style="display:flex;justify-content:flex-end">
          <button class="btn btn-primary btn-sm" type="button" id="sugSubmit">提交</button>
        </div>
      </section>
      <section class="weight-card">
        <h3>建议存档</h3>
        <p class="suggest-note">待定可采纳或拒绝。拒绝必须写理由，由发起人确认后才算拒绝结案。采纳给发起人 +${esc(pack.adoptPoints)} 权重分，并留下记录。</p>
        <table class="weight-table">
          <thead>
            <tr><th>时间</th><th>发起人</th><th>建议</th><th>状态</th><th>记录</th><th>操作</th></tr>
          </thead>
          <tbody>
            ${
              list.length
                ? list
                    .map((s) => {
                      const mine = s.authorUserId === state.user.id;
                      const record =
                        s.status === "adopted"
                          ? `采纳 +${esc(s.scoreDelta)}`
                          : s.rejectReason
                            ? esc(s.rejectReason)
                            : "—";
                      let actions = "";
                      if (s.status === "pending" && canManage()) {
                        actions = `<button class="btn btn-primary btn-sm" type="button" data-adopt="${esc(s.id)}">采纳</button>
                          <button class="btn btn-danger btn-sm" type="button" data-reject="${esc(s.id)}">拒绝</button>`;
                      } else if (s.status === "reject_pending" && mine) {
                        actions = `<button class="btn btn-primary btn-sm" type="button" data-ack="${esc(s.id)}">确认理由</button>`;
                      } else {
                        actions = `<span style="color:var(--ink-soft)">—</span>`;
                      }
                      const when = (s.createdAt || "").slice(0, 16).replace("T", " ");
                      return `<tr id="sug-${esc(s.id)}" data-sug-row="${esc(s.id)}" class="${state.highlightSuggestionId === s.id ? "row-flash" : ""}">
                        <td>${esc(when)}</td>
                        <td>${esc(userName(s.authorUserId))}</td>
                        <td class="sug-content">${esc(s.content)}</td>
                        <td>${esc(suggestionStatusLabel(s.status))}</td>
                        <td class="sug-content">${record}</td>
                        <td class="sug-actions">${actions}</td>
                      </tr>`;
                    })
                    .join("")
                : `<tr><td colspan="6" class="empty-cell">暂无建议</td></tr>`
            }
          </tbody>
        </table>
      </section>
    </div>`;

  body.querySelectorAll("[data-mode]").forEach((b) => {
    b.onclick = () => {
      state.mode = b.getAttribute("data-mode");
      renderTreeBody();
    };
  });
  document.getElementById("sugSubmit").onclick = async () => {
    const content = document.getElementById("sugContent").value.trim();
    if (content.length < 4) return toast("建议至少 4 个字");
    try {
      await api.createSuggestion(state.projectId, { content });
      toast("已存档");
      renderSuggestionPool(body);
    } catch (e) {
      toast(e.message);
    }
  };
  body.querySelectorAll("[data-adopt]").forEach((btn) => {
    btn.onclick = async () => {
      try {
        await api.adoptSuggestion(btn.getAttribute("data-adopt"));
        toast("已采纳，权重已加分");
        renderSuggestionPool(body);
      } catch (e) {
        toast(e.message);
      }
    };
  });
  body.querySelectorAll("[data-reject]").forEach((btn) => {
    btn.onclick = () => openRejectReasonModal(btn.getAttribute("data-reject"), body);
  });
  body.querySelectorAll("[data-ack]").forEach((btn) => {
    btn.onclick = async () => {
      try {
        await api.ackRejectSuggestion(btn.getAttribute("data-ack"));
        toast("已确认拒绝理由");
        renderSuggestionPool(body);
      } catch (e) {
        toast(e.message);
      }
    };
  });
  const focusId = state.highlightSuggestionId;
  if (focusId) {
    const row = document.getElementById(`sug-${focusId}`);
    row?.scrollIntoView({ block: "center", behavior: "smooth" });
    state.highlightSuggestionId = null;
  }
}


function weightRecipe(params = {}) {
  const lambda = params.lambda ?? 2;
  const mu = params.mu ?? 0.01;
  const assist = params.assistWeight ?? 0.2;
  const adopt = params.suggestionAdoptPoints ?? 2;
  // 初始化=0、触发清单等口径只在 server/src/contrib.js 约束，页面不展示说教文案
  const items = [
    { sign: "+", tone: "plus", name: "做成的事", text: "结果评价后才加分。有任务节点时，只把价值分给已完成节点的主责；没有节点则整枝记给枝主责。未评 ×0。" },
    { sign: "−", tone: "minus", name: "拖过期", text: `周目标逾期，或节点过了日期仍未完成 / 标为延期，每条扣 ${lambda} 分。封存后不再新计。` },
    { sign: "−", tone: "minus", name: "花得多、价值少", text: `只按已完成节点分摊的成本计（系数 ${mu}）。未评不加也不扣。` },
    { sign: "+", tone: "plus", name: "帮别人做成", text: `协助完成，或已完成节点上满意度大于 0，按价值的 ${assist} 倍加分。` },
    { sign: "+", tone: "plus", name: "建议被采纳", text: `建议被采纳，每条加 ${adopt} 分。` },
  ];
  return `
    <section class="weight-recipe" aria-label="权重组成">
      <div class="weight-recipe-row">
        ${items
          .map(
            (it) => `<article class="weight-piece ${it.tone}">
              <span class="weight-sign">${it.sign}</span>
              <strong>${it.name}</strong>
              <p>${it.text}</p>
            </article>`
          )
          .join("")}
      </div>
    </section>`;
}

async function renderWeightLedger(body) {
  body.innerHTML = `
    <div class="tree-canvas weight-canvas">
      <div class="weight-head">
        ${structureSubTabs()}
        <button class="btn btn-primary btn-sm" type="button" id="btnWeightChart">权重统计</button>
      </div>
      <div class="weight-loading">加载权重流水…</div>
    </div>`;
  bindStructureTabs(body);

  let ledger = { formula: "", people: [], events: [] };
  try {
    ledger = await api.weightLedger(state.projectId);
  } catch (e) {
    toast(e.message);
  }
  state.weightLedger = ledger;
  const person = (ledger.people || []).find((p) => p.userId === state.weightPersonId);
  const events = (ledger.events || []).filter(
    (ev) => !state.weightPersonId || ev.userId === state.weightPersonId
  );

  body.innerHTML = `
    <div class="tree-canvas weight-canvas">
      <div class="weight-head">
        ${structureSubTabs()}
        <button class="btn btn-primary btn-sm" type="button" id="btnWeightChart">权重统计</button>
      </div>
      ${weightRecipe(ledger.params)}
      ${
        person
          ? `<div class="weight-filter">正在看 <strong>${esc(person.displayName)}</strong> 的权重流水
              <button class="btn btn-ghost btn-sm" type="button" id="btnClearWeight">看全部</button>
            </div>`
          : ""
      }
      <section class="weight-card">
        <table class="weight-table">
          <thead>
            <tr><th>时间</th><th>成员</th><th>事件</th><th>证据</th><th>权重</th></tr>
          </thead>
          <tbody>
            ${
              events.length
                ? events
                    .map((ev) => {
                      const when = String(ev.at || "").slice(0, 16).replace("T", " ");
                      const sign = ev.delta > 0 ? "plus" : ev.delta < 0 ? "minus" : "";
                      const num = ev.delta > 0 ? `+${ev.delta}` : String(ev.delta);
                      const link = ev.target?.id
                        ? `<button type="button" class="evidence-link" data-goto="${esc(ev.target.type)}" data-id="${esc(ev.target.id)}">${esc(ev.target.label || ev.title || "打开")}</button>`
                        : `<span>${esc(ev.title || "—")}</span>`;
                      return `<tr>
                        <td>${esc(when)}</td>
                        <td>${esc(ev.userName)}</td>
                        <td><strong>${esc(ev.kind)}</strong><div class="weight-sub">${esc(ev.evidence || "")}</div></td>
                        <td class="sug-content">${link}</td>
                        <td class="delta ${sign}">${esc(num)}</td>
                      </tr>`;
                    })
                    .join("")
                : `<tr><td colspan="5" class="empty-cell">暂无权重流水</td></tr>`
            }
          </tbody>
        </table>
      </section>
    </div>`;
  bindStructureTabs(body);
  document.getElementById("btnWeightChart").onclick = () => openWeightChart(ledger);
  body.querySelectorAll("[data-goto]").forEach((btn) => {
    btn.onclick = () => locateWeightTarget(btn.getAttribute("data-goto"), btn.getAttribute("data-id"));
  });
  const clearBtn = document.getElementById("btnClearWeight");
  if (clearBtn) {
    clearBtn.onclick = () => {
      state.weightPersonId = null;
      renderTreeBody();
    };
  }
}

async function locateWeightTarget(type, id) {
  if (!type || !id) return;
  if (type === "suggestion") {
    await openSuggestionDrawer(id);
    return;
  }
  if (!state.branches.some((b) => b.id === id)) {
    const data = await api.branches(state.projectId);
    applyBranchPack(data);
  }
  if (!state.branches.some((b) => b.id === id)) {
    toast("这条开发计划已不在本项目");
    return;
  }
  await openBranchDrawer(id);
}

async function openSuggestionDrawer(id) {
  let pack = { suggestions: [] };
  try {
    pack = await api.suggestions(state.projectId);
  } catch (e) {
    toast(e.message);
    return;
  }
  const s = (pack.suggestions || []).find((x) => x.id === id);
  if (!s) {
    toast("这条建议已不在本项目");
    return;
  }
  const drawer = document.getElementById("drawer");
  const overlay = document.getElementById("overlay");
  const when = String(s.createdAt || "").slice(0, 16).replace("T", " ");
  const record =
    s.status === "adopted"
      ? `采纳 +${s.scoreDelta ?? 0}`
      : s.rejectReason
        ? s.rejectReason
        : "尚无处理记录";
  document.getElementById("drawerTitle").textContent = "建议";
  document.getElementById("drawerBody").innerHTML = `
    <div class="hint">仍在团队权重结构。关闭抽屉回到这条流水。</div>
    <div class="grid-2">
      <div class="field"><label>发起人</label><div class="evidence-read">${esc(userName(s.authorUserId))}</div></div>
      <div class="field"><label>时间</label><div class="evidence-read">${esc(when || "—")}</div></div>
    </div>
    <div class="field"><label>状态</label><div class="evidence-read">${esc(suggestionStatusLabel(s.status))}</div></div>
    <div class="field"><label>建议内容</label><div class="evidence-read">${esc(s.content)}</div></div>
    <div class="field"><label>处理记录</label><div class="evidence-read">${esc(record)}</div></div>`;
  document.getElementById("drawerFoot").innerHTML = "";
  drawer.classList.add("open");
  overlay.classList.add("open");
  drawer.setAttribute("aria-hidden", "false");
  const close = () => {
    drawer.classList.remove("open");
    overlay.classList.remove("open");
    drawer.setAttribute("aria-hidden", "true");
  };
  document.getElementById("btnCloseDrawer").onclick = close;
  overlay.onclick = close;
}

async function openWeightChart(ledger) {
  const modal = document.getElementById("projectModal");
  const overlay = document.getElementById("overlay");
  if (!modal || !overlay) return;
  const slices = (ledger.people || []).filter((p) => p.weight > 0);
  modal.classList.add("weight-chart-modal");
  modal.innerHTML = `
    <h3>权重统计</h3>
    <p>按人汇总正向权重。双击扇区，筛选此人的流水。</p>
    <div id="weightPie" class="weight-pie"></div>
    <div class="modal-actions">
      <button class="btn btn-ghost btn-sm" type="button" id="weightChartClose">关闭</button>
    </div>`;
  modal.classList.add("open");
  overlay.classList.add("open");
  let chart;
  const close = () => {
    chart?.dispose();
    modal.classList.remove("open", "weight-chart-modal");
    overlay.classList.remove("open");
    modal.innerHTML = "";
  };
  document.getElementById("weightChartClose").onclick = close;
  overlay.onclick = (e) => {
    if (e.target === overlay) close();
  };
  if (!slices.length) {
    document.getElementById("weightPie").innerHTML = `<div class="weight-loading">暂无正向权重可画饼</div>`;
    return;
  }
  const echarts = await import("echarts");
  const lib = echarts.init ? echarts : echarts.default;
  chart = lib.init(document.getElementById("weightPie"));
  chart.setOption({
    tooltip: {
      trigger: "item",
      formatter: (p) => `${p.name}<br/>权重 ${p.value}<br/>占比 ${p.percent}%`,
    },
    series: [
      {
        type: "pie",
        radius: ["38%", "68%"],
        center: ["50%", "50%"],
        data: slices.map((p) => ({ name: p.displayName, value: p.weight, userId: p.userId })),
        label: { formatter: "{b}\n{d}%" },
      },
    ],
  });
  chart.on("dblclick", (params) => {
    const userId = params?.data?.userId;
    if (!userId) return;
    state.weightPersonId = userId;
    close();
    renderTreeBody();
  });
}

async function renderTreeBody() {
  const body = document.getElementById("projectBody");
  if (state.mode === "pool") {
    await renderSuggestionPool(body);
    return;
  }
  const levels = levelsFromTree(state.tree);
  const treeHtml = `
    <div class="tree-stage">
      <div class="tree-layout" id="treeLayout">
        <svg class="tree-links" id="treeLinks" aria-hidden="true"></svg>
        ${levels
          .map(
            (lv) =>
              `<div class="tree-level">${lv
                .map((n) => branchCard(n, false))
                .join("")}</div>`
          )
          .join("")}
      </div>
    </div>`;

  if (state.mode === "skeleton") {
    await renderWeightLedger(body);
    return;
  }

  body.innerHTML = `
    <div class="tree-canvas">
      ${structureSubTabs()}
      ${treeHtml}
    </div>`;
  body.querySelectorAll("[data-mode]").forEach((b) => {
    b.onclick = () => {
      state.mode = b.getAttribute("data-mode");
      renderTreeBody();
    };
  });
  bindTreeNodeEvents(body);
  if (state.dutyOpenBranchId && state.branches.some((b) => b.id === state.dutyOpenBranchId)) {
    const openId = state.dutyOpenBranchId;
    state.dutyOpenBranchId = "";
    openBranchDrawer(openId);
  }
}

function branchCard(n, skeleton) {
  const isRoot = !n.parentId;
  const cls = [
    "branch-node",
    isRoot ? "root" : "",
    n.status === "draft" ? "draft" : "",
    skeleton ? "skeleton" : "",
  ]
    .filter(Boolean)
    .join(" ");
  const ox = Number(n.offsetX) || 0;
  const parentAttr = ` data-parent="${esc(n.parentId || "")}" data-offset-x="${ox}"`;
  const styleAttr = ox ? ` style="transform:translateX(${ox}px)"` : "";
  const confirmed = n.status === "approved";
  return `<div role="button" tabindex="0" class="${cls}" data-branch="${esc(n.id)}"${parentAttr}${styleAttr}>
    <span class="rel-handle" title="拖到另一模块，建立关系">关系</span>
    <div class="bn-title">${esc(n.title || "未命名")}</div>
    <div class="bn-meta">
      <span class="pill ${confirmed ? "pill-done" : "pill-pending"}">${confirmed ? "已确认" : "待确认"}</span>
    </div>
  </div>`;
}

async function openBranchDrawer(branchId) {
  state.selectedBranchId = branchId;
  let b = state.branches.find((x) => x.id === branchId);
  if (!b) return;
  const { plans, currentWeek } = await api.weekly(branchId);
  const plan = plans.find((p) => p.weekKey === currentWeek) || {
    weekKey: currentWeek,
    goals: [],
    resultSummary: "",
    resultQuality: null,
  };

  const drawer = document.getElementById("drawer");
  const overlay = document.getElementById("overlay");
  document.getElementById("drawerTitle").textContent = b.title || "枝详情";
  document.getElementById("drawerBody").innerHTML = `
    <div class="hint">写清这个分支做什么、为什么要加。超管确认后才算正式分支；确认后这三项仍可改，不必再确认。</div>
    <div class="field"><label>标题</label><input id="brTitle" value="${esc(b.title)}" /></div>
    <div class="field"><label>分支功能</label><textarea id="brScenario" placeholder="这个分支负责什么">${esc(b.scenario)}</textarea></div>
    <div class="field"><label>为什么新增</label><textarea id="brNote" placeholder="为什么现在要加这一支">${esc(b.note)}</textarea></div>
    ${
      b.status === "approved"
        ? `<div class="section-card">
            <h4>本周规划 · ${esc(currentWeek)}</h4>
            <div class="hint">目标必须写截止日期，逾期未完成会触发超时扣分；结果评价后才有价值入账（未评 = 0）。</div>
            <div class="field">
              <label>本周目标（可并行）</label>
              <div id="wkGoalsList" class="goal-list"></div>
              <button class="btn btn-ghost btn-sm" type="button" id="wkAddGoal">+ 加一条目标</button>
            </div>
            <div class="field"><label>周结果</label><textarea id="wkResult">${esc(plan.resultSummary || "")}</textarea></div>
            ${
              canManage()
                ? `<div class="field"><label>结果评价（触发价值入账）</label>
                    <select id="wkQuality">
                      <option value="">未评（0 分）</option>
                      ${["低于预期", "达标", "超预期"]
                        .map(
                          (q) =>
                            `<option value="${q}" ${plan.resultQuality === q ? "selected" : ""}>${q}</option>`
                        )
                        .join("")}
                    </select>
                  </div>`
                : `<div class="hint">结果评价由管理者给出后，才会按「价值分 × 结果系数」入账。</div>`
            }
            <div class="field"><label>@协助（选人）</label>
              <select id="asTo"><option value="">—</option>${state.users
                .filter((u) => u.id !== state.user.id)
                .map((u) => `<option value="${esc(u.id)}">${esc(u.displayName)}</option>`)
                .join("")}</select>
            </div>
            <div class="field"><label>协助内容</label><input id="asContent" placeholder="需要对方做什么" /></div>
          </div>`
        : `<div class="hint warn">还待超管确认。补上功能描述和新增原因后，由超管确认，才能写周计划和挂任务。</div>`
    }`;

  document.getElementById("drawerFoot").innerHTML = `
    <div class="right" style="width:100%;display:flex;flex-wrap:wrap;gap:8px;justify-content:flex-end">
      <button class="btn btn-ghost btn-sm" id="brChild" type="button">在此下长枝</button>
      ${b.status === "approved" ? `<button class="btn btn-ghost btn-sm" id="brTasks" type="button">本枝任务</button>` : ""}
      <button class="btn btn-primary btn-sm" id="brSave" type="button">保存</button>
      ${
        b.status === "draft" && isSuper()
          ? `<button class="btn btn-primary btn-sm" id="brApprove" type="button">确认新增</button>`
          : ""
      }
    </div>`;

  drawer.classList.add("open");
  overlay.classList.add("open");
  drawer.setAttribute("aria-hidden", "false");
  const close = () => {
    drawer.classList.remove("open");
    overlay.classList.remove("open");
    drawer.setAttribute("aria-hidden", "true");
  };
  document.getElementById("btnCloseDrawer").onclick = close;
  overlay.onclick = close;

  const goalsList = document.getElementById("wkGoalsList");
  if (goalsList) {
    const paintGoals = (goals) => {
      goalsList.innerHTML = goals
        .map(
          (g, i) => `<div class="goal-row" data-id="${esc(g.id || `g${Date.now()}_${i}`)}">
            <input class="goal-text" data-k="text" placeholder="目标内容" value="${esc(g.text || "")}" />
            <input class="goal-due" data-k="dueDate" type="date" value="${esc(g.dueDate || "")}" title="截止日期" />
            <select class="goal-status" data-k="status" title="完成状态">
              <option value="open" ${g.status !== "done" ? "selected" : ""}>未完成</option>
              <option value="done" ${g.status === "done" ? "selected" : ""}>已完成</option>
            </select>
            <button class="btn btn-ghost btn-sm goal-del" type="button" data-del>删</button>
          </div>`
        )
        .join("");
      goalsList.querySelectorAll("[data-del]").forEach((btn) => {
        btn.onclick = () => {
          const next = readGoals().filter((g) => g.id !== btn.closest(".goal-row")?.getAttribute("data-id"));
          paintGoals(next.length ? next : [{ id: `g${Date.now()}`, text: "", dueDate: "", status: "open" }]);
        };
      });
    };
    const readGoals = () =>
      [...goalsList.querySelectorAll(".goal-row")].map((row) => ({
        id: row.getAttribute("data-id") || `g${Date.now()}`,
        text: row.querySelector('[data-k="text"]').value.trim(),
        dueDate: row.querySelector('[data-k="dueDate"]').value || null,
        status: row.querySelector('[data-k="status"]').value || "open",
      }));
    paintGoals(
      (plan.goals || []).length > 0
        ? plan.goals
        : [{ id: `g${Date.now()}`, text: "", dueDate: "", status: "open" }]
    );
    document.getElementById("wkAddGoal").onclick = () => {
      paintGoals([...readGoals(), { id: `g${Date.now()}`, text: "", dueDate: "", status: "open" }]);
    };
  }

  document.getElementById("brSave").onclick = async () => {
    try {
      await api.patchBranch(b.id, {
        title: document.getElementById("brTitle").value.trim(),
        scenario: document.getElementById("brScenario").value.trim(),
        note: document.getElementById("brNote").value.trim(),
      });
      if (b.status === "approved") {
        const goals = [...document.querySelectorAll("#wkGoalsList .goal-row")]
          .map((row) => ({
            id: row.getAttribute("data-id") || `g${Date.now()}`,
            text: row.querySelector('[data-k="text"]').value.trim(),
            dueDate: row.querySelector('[data-k="dueDate"]').value || null,
            status: row.querySelector('[data-k="status"]').value || "open",
          }))
          .filter((g) => g.text);
        const payload = {
          goals,
          resultSummary: document.getElementById("wkResult").value,
        };
        const q = document.getElementById("wkQuality");
        if (q) payload.resultQuality = q.value || null;
        await api.putWeekly(b.id, currentWeek, payload);
        const to = document.getElementById("asTo")?.value;
        const content = document.getElementById("asContent")?.value?.trim();
        if (to && content) {
          await api.createAssist({ toUserId: to, branchId: b.id, content });
          state.assists = (await api.myAssists()).assists;
        }
      }
      const data = await api.branches(state.projectId);
      applyBranchPack(data);
      toast("已保存");
      close();
      render();
    } catch (e) {
      toast(e.message);
    }
  };

  const ap = document.getElementById("brApprove");
  if (ap) {
    ap.onclick = async () => {
      try {
        const title = document.getElementById("brTitle").value.trim();
        const scenario = document.getElementById("brScenario").value.trim();
        const note = document.getElementById("brNote").value.trim();
        if (!title || !scenario || !note) return toast("请写上标题、分支功能和为什么新增");
        await api.patchBranch(b.id, { title, scenario, note });
        await api.approveBranch(b.id);
        const data = await api.branches(state.projectId);
        applyBranchPack(data);
        toast("已确认，这个分支正式生效");
        openBranchDrawer(b.id);
        renderTreeBody();
      } catch (e) {
        toast(e.message);
      }
    };
  }

  document.getElementById("brChild").onclick = async () => {
    close();
    await createChildBranch(b.id);
  };
  const tasksBtn = document.getElementById("brTasks");
  if (tasksBtn) {
    tasksBtn.onclick = () => {
      close();
      enterBranchTasks(b.id);
    };
  }
}

async function renderTimelineBody() {
  const body = document.getElementById("projectBody");
  body.innerHTML = `<div class="timeline-board" id="taskBoard">加载中…</div>`;
  const { tasks } = await api.tasks(state.projectId, state.filterBranchId);
  state.tasks = tasks;
  const board = document.getElementById("taskBoard");
  if (!tasks.length) {
    board.innerHTML = `<div class="empty"><strong>暂无任务</strong>点右上「新建任务」为本枝添加交付编排。</div>`;
  } else {
    board.innerHTML =
      tasks
        .map((t) => {
          const st = taskStatus(t);
          const pg = progress(t);
          const leads = [...new Set((t.nodes || []).map((n) => n.lead?.name).filter(Boolean))];
          const desc = (t.description || "").trim();
          const leadMark = (leads[0] || "未").trim().slice(0, 1);
          const fmtDay = (d) => String(d).replace(/-/g, ".");
          const timeLabel =
            t.startDate && t.endDate
              ? t.startDate === t.endDate
                ? fmtDay(t.startDate)
                : `${fmtDay(t.startDate)} → ${fmtDay(t.endDate)}`
              : "未排期";
          return `<article class="task ${t.sealed ? "sealed" : ""}">
          <div class="task-head">
            <div class="task-glance">
              <div class="task-cell task-cell-name">
                <span class="task-avatar" aria-hidden="true">${esc(leadMark)}</span>
                <div class="task-copy">
                  <div class="task-title-row">
                    <h3 class="task-title">${esc(t.title || "未命名任务")}</h3>
                    <span class="pill pill-${esc(st)}">${esc(statusLabel(st))}</span>
                  </div>
                </div>
              </div>
              <div class="task-cell">
                <span class="task-cell-k">说明</span>
                <strong>${desc ? esc(desc) : "—"}</strong>
              </div>
              <div class="task-cell">
                <span class="task-cell-k">负责人</span>
                <strong>${leads.length ? esc(leads.join(" · ")) : "未指定"}</strong>
              </div>
              <div class="task-cell task-cell-time">
                <span class="task-cell-k">时间节点</span>
                <strong>${esc(timeLabel)}</strong>
              </div>
              <div class="task-actions">
                <button class="btn btn-ghost btn-sm" data-add-node="${esc(t.id)}" type="button">+ 节点</button>
                <button class="btn btn-ghost btn-sm" data-edit-task="${esc(t.id)}" type="button">编辑</button>
                <button class="btn btn-ghost btn-sm" data-seal="${esc(t.id)}" type="button">${t.sealed ? "解除封存" : "封存"}</button>
              </div>
            </div>
          </div>
          <div class="timeline-wrap"><div class="timeline">
            <div class="rail"><div class="rail-progress" style="width:${pg.pct}%"></div></div>
            <div class="nodes">
              ${(t.nodes || [])
                .map((n, i) => {
                  if (!n.id) n.id = `legacy_${t.id}_${i}`;
                  const files = Array.isArray(n.files) ? n.files : [];
                  return `<button type="button" class="node" data-status="${esc(n.status)}" data-open-node="${esc(t.id)}" data-node-id="${esc(n.id)}">
                  <div class="node-dot"></div>
                  <div class="node-card">
                    <div class="node-date">${esc(n.date || "—")}</div>
                    <div class="node-deliverable">${esc(n.deliverable || "")}</div>
                    <div class="node-kind">${esc(kindLabel(n.kind || "功能"))}</div>
                    <div class="person-row"><span class="tag tag-lead">主责</span><span class="meta"><span class="name">${esc(n.lead?.name || "—")}</span></span></div>
                    ${(n.collaborators || [])
                      .map(
                        (c) =>
                          `<div class="person-row"><span class="tag tag-collab">协作</span><span class="meta"><span class="name">${esc(c.name)}</span>${c.satisfaction ? `<span class="stars">${"★".repeat(c.satisfaction)}</span>` : ""}</span></div>`
                      )
                      .join("")}
                    ${
                      files.length
                        ? `<div class="node-files">${files
                            .map(
                              (f) =>
                                `<a class="node-file-link" href="#" data-file-preview="${esc(f.id)}" data-task="${esc(t.id)}" data-node="${esc(n.id)}">${esc(f.name)}</a>`
                            )
                            .join("")}</div>`
                        : ""
                    }
                    ${n.status === "delayed" && n.delayReason ? `<div class="node-note">延期：${esc(n.delayReason)}</div>` : ""}
                  </div>
                </button>`;
                })
                .join("")}
            </div>
          </div></div>
          <div class="task-foot"><span class="progress-text">${pg.done}/${pg.total} · ${pg.pct}%</span></div>
        </article>`;
        })
        .join("");
  }
  board.querySelectorAll("[data-edit-task]").forEach((btn) => {
    btn.onclick = () => openTaskDrawer(btn.getAttribute("data-edit-task"));
  });
  board.querySelectorAll("[data-add-node]").forEach((btn) => {
    btn.onclick = () => openNodeModal(btn.getAttribute("data-add-node"), null);
  });
  board.querySelectorAll("[data-open-node]").forEach((btn) => {
    const taskId = btn.getAttribute("data-open-node");
    const nodeId = btn.getAttribute("data-node-id");
    btn.onclick = () => openNodeModal(taskId, nodeId);
    btn.oncontextmenu = (e) => {
      e.preventDefault();
      e.stopPropagation();
      showNodeContextMenu(e.clientX, e.clientY, taskId, nodeId);
    };
  });
  board.querySelectorAll("[data-file-preview]").forEach((a) => {
    a.onclick = async (e) => {
      e.preventDefault();
      e.stopPropagation();
      const task = state.tasks.find((x) => x.id === a.getAttribute("data-task"));
      const node = (task?.nodes || []).find((n) => n.id === a.getAttribute("data-node"));
      let file = (node?.files || []).find((f) => f.id === a.getAttribute("data-file-preview"));
      if (!file) {
        try {
          const pack = await api.listNodeFiles(a.getAttribute("data-node"));
          file = (pack.files || []).find((f) => f.id === a.getAttribute("data-file-preview"));
        } catch (err) {
          return toast(err.message);
        }
      }
      if (file) openFilePreview(file);
    };
  });
  board.querySelectorAll("[data-seal]").forEach((btn) => {
    btn.onclick = () => toggleSealTask(btn.getAttribute("data-seal"));
  });
  if (state.dutyOpenTaskId && state.tasks.some((t) => t.id === state.dutyOpenTaskId)) {
    const openId = state.dutyOpenTaskId;
    state.dutyOpenTaskId = "";
    openTaskDrawer(openId);
  }
}

function shiftDate(ymd, days) {
  const base = ymd && /^\d{4}-\d{2}-\d{2}$/.test(ymd) ? ymd : new Date().toISOString().slice(0, 10);
  const d = new Date(`${base}T00:00:00`);
  d.setDate(d.getDate() + days);
  return d.toISOString().slice(0, 10);
}

function hideNodeContextMenu() {
  document.getElementById("nodeCtx")?.remove();
}

function showNodeContextMenu(x, y, taskId, nodeId) {
  hideNodeContextMenu();
  hideTreeContextMenu();
  const task = state.tasks.find((t) => t.id === taskId);
  if (!task) return;
  const menu = document.createElement("div");
  menu.className = "tree-ctx";
  menu.id = "nodeCtx";
  menu.style.left = `${Math.min(x, window.innerWidth - 200)}px`;
  menu.style.top = `${Math.min(y, window.innerHeight - 140)}px`;
  if (task.sealed) {
    menu.innerHTML = `<button type="button" data-act="open">查看节点</button>`;
  } else {
    menu.innerHTML = `
      <button type="button" data-act="left">← 左侧添加节点</button>
      <button type="button" data-act="right">右侧添加节点 →</button>
      <button type="button" data-act="open">编辑节点</button>
    `;
  }
  document.body.appendChild(menu);
  menu.querySelector('[data-act="open"]').onclick = () => {
    hideNodeContextMenu();
    openNodeModal(taskId, nodeId);
  };
  const left = menu.querySelector('[data-act="left"]');
  const right = menu.querySelector('[data-act="right"]');
  if (left) {
    left.onclick = () => {
      hideNodeContextMenu();
      openNodeModal(taskId, null, { relativeTo: nodeId, side: "left" });
    };
  }
  if (right) {
    right.onclick = () => {
      hideNodeContextMenu();
      openNodeModal(taskId, null, { relativeTo: nodeId, side: "right" });
    };
  }
  const closer = (ev) => {
    if (!menu.contains(ev.target)) {
      hideNodeContextMenu();
      document.removeEventListener("mousedown", closer, true);
    }
  };
  setTimeout(() => document.addEventListener("mousedown", closer, true), 0);
}

function taskStatus(task) {
  if (task.sealed) return "sealed";
  const nodes = task.nodes || [];
  if (nodes.some((n) => n.status === "delayed")) return "delayed";
  if (nodes.length && nodes.every((n) => n.status === "done")) return "done";
  if (nodes.some((n) => n.status === "in_progress" || n.status === "done")) return "in_progress";
  return "pending";
}
function progress(task) {
  const nodes = task.nodes || [];
  if (!nodes.length) return { done: 0, total: 0, pct: 0 };
  const done = nodes.filter((n) => n.status === "done").length;
  return { done, total: nodes.length, pct: Math.round((done / nodes.length) * 100) };
}
function statusLabel(s) {
  return { pending: "待开始", in_progress: "进行中", done: "已完成", delayed: "延期", sealed: "已封存" }[s] || s;
}

const SATISFACTION = [
  { value: 1, label: "不满意" },
  { value: 2, label: "一般" },
  { value: 3, label: "良好" },
  { value: 4, label: "优秀" },
  { value: 5, label: "超预期" },
];

function nid(prefix) {
  return `${prefix}_${Date.now().toString(36)}${Math.random().toString(16).slice(2, 6)}`;
}

const NODE_KINDS = [
  { value: "方案", label: "方案" },
  { value: "demo", label: "demo" },
  { value: "功能", label: "功能" },
];

function emptyNode() {
  return {
    id: nid("node"),
    date: new Date().toISOString().slice(0, 10),
    deliverable: "",
    kind: "功能",
    note: "",
    status: "pending",
    delayReason: "",
    lead: { userId: "", name: "", role: "" },
    collaborators: [],
    files: [],
  };
}

function kindLabel(kind) {
  return NODE_KINDS.find((k) => k.value === kind)?.label || kind || "功能";
}

async function openFilePreview(file, opts = {}) {
  const modal = document.getElementById("projectModal");
  const overlay = document.getElementById("overlay");
  if (!modal || !overlay || !file) return;
  const url = opts.url || api.nodeFileUrl(file.id);
  const kind = file.preview || "other";
  modal.classList.add("file-preview-modal");
  modal.innerHTML = `
    <div class="file-preview-head">
      <h3>${esc(file.name)}</h3>
      <button class="btn btn-ghost btn-sm" type="button" id="fpClose">关闭</button>
    </div>
    <div class="file-preview-body" id="fpBody"><div class="weight-loading">加载预览…</div></div>`;
  modal.classList.add("open");
  overlay.classList.add("open");
  const close = () => {
    modal.classList.remove("open", "file-preview-modal");
    overlay.classList.remove("open");
    modal.innerHTML = "";
    if (typeof opts.onClose === "function") opts.onClose();
  };
  document.getElementById("fpClose").onclick = close;
  overlay.onclick = (e) => {
    if (e.target === overlay) close();
  };
  const body = document.getElementById("fpBody");
  if (kind === "image") {
    body.innerHTML = `<img class="file-preview-img" src="${esc(url)}" alt="${esc(file.name)}" />`;
    return;
  }
  if (kind === "pdf") {
    body.innerHTML = `<iframe class="file-preview-frame" title="${esc(file.name)}" src="${esc(url)}"></iframe>`;
    return;
  }
  if (kind === "docx") {
    try {
      const token = getToken();
      const res = await fetch(url, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!res.ok) throw new Error("无法读取文档");
      const buf = await res.arrayBuffer();
      const mammoth = await import("mammoth");
      const lib = mammoth.convertToHtml ? mammoth : mammoth.default;
      const result = await lib.convertToHtml({ arrayBuffer: buf });
      body.innerHTML = `<div class="file-preview-docx">${result.value || "<p>（空文档）</p>"}</div>`;
    } catch (e) {
      body.innerHTML = `<div class="empty"><strong>预览失败</strong>${esc(e.message)}<br/><a href="${esc(url)}" target="_blank" rel="noreferrer">下载原文件</a></div>`;
    }
    return;
  }
  body.innerHTML = `<div class="empty"><strong>暂不支持预览</strong><a href="${esc(url)}" target="_blank" rel="noreferrer">下载原文件</a></div>`;
}

async function toggleSealTask(taskId) {
  const t = state.tasks.find((x) => x.id === taskId);
  if (!t) return;
  try {
    await api.putTask(t.id, { sealed: !t.sealed });
    toast(t.sealed ? "已解除封存" : "已封存");
    renderTimelineBody();
  } catch (e) {
    toast(e.message);
  }
}

function paintTaskNodesInDrawer() {
  const box = document.getElementById("tkNodeList");
  if (!box) return;
  const nodes = state.taskNodeDraft || [];
  box.innerHTML = nodes.length
    ? nodes
        .map(
          (n) => `<button type="button" class="btn btn-ghost btn-sm" data-draft-node="${esc(n.id)}">${esc(n.date || "—")} · ${esc(n.deliverable || "未命名")} · ${esc(n.lead?.name || "未指定主责")}</button>`
        )
        .join("")
    : `<div class="hint">还没有节点。点「+ 节点」添加交付时间点。</div>`;
  box.querySelectorAll("[data-draft-node]").forEach((btn) => {
    btn.onclick = () => openNodeModal(null, btn.getAttribute("data-draft-node"));
  });
}

function insertNodeBeside(list, draft, relativeTo, side) {
  const idx = list.findIndex((n) => n.id === relativeTo);
  if (idx < 0) return [...list, draft];
  const next = [...list];
  next.splice(side === "left" ? idx : idx + 1, 0, draft);
  return next;
}

function openNodeModal(taskId, nodeId, opts = {}) {
  const task = taskId ? state.tasks.find((x) => x.id === taskId) : null;
  const draftMode = !task;
  const nodes = draftMode ? state.taskNodeDraft || [] : task.nodes || [];
  const isNew = !nodeId;
  const relativeTo = opts.relativeTo || null;
  const side = opts.side === "left" ? "left" : opts.side === "right" ? "right" : null;
  const anchor = relativeTo ? nodes.find((n) => n.id === relativeTo) : null;
  const source = isNew
    ? {
        ...emptyNode(),
        date: side === "left"
          ? shiftDate(anchor?.date, -1)
          : side === "right"
            ? shiftDate(anchor?.date, 1)
            : emptyNode().date,
        lead: {
          userId: anchor?.lead?.userId || state.user?.id || "",
          name: anchor?.lead?.name || state.user?.displayName || "",
          role: "",
        },
      }
    : nodes.find((n) => n.id === nodeId);
  if (!source) return toast("节点不存在");
  const draft = JSON.parse(JSON.stringify(source));
  if (!Array.isArray(draft.collaborators)) draft.collaborators = [];
  if (!draft.kind) draft.kind = "功能";
  if (!Array.isArray(draft.files)) draft.files = [];
  const locked = !!(task && task.sealed);
  const modal = document.getElementById("nodeModal");
  const overlay = document.getElementById("overlay");
  if (!modal || !overlay) return;
  let actAsLead =
    !locked && (canManage() || !draft.lead?.userId || draft.lead.userId === state.user?.id);
  const branchId = task?.branchId || state.filterBranchId;

  const refreshFiles = async () => {
    try {
      const pack = await api.listNodeFiles(draft.id);
      draft.files = pack.files || [];
    } catch {
      /* 新建节点尚无文件也正常 */
    }
  };

  const paint = () => {
    const leadId = draft.lead?.userId || "";
    const canLead = actAsLead && !locked;
    const gateDisabled = locked || !(canManage() || !leadId || leadId === state.user?.id);
    const needSchemeFile = !isNew && !draftMode && draft.kind === "方案" && draft.status === "done";
    const pickedName = draft._pickedName || "";
    modal.innerHTML = `
      <h3>${isNew ? (side === "left" ? "左侧新增节点" : side === "right" ? "右侧新增节点" : "新增节点") : locked ? "查看节点" : "编辑节点"}</h3>
      <p>${side ? `将插在当前节点${side === "left" ? "左侧（更早）" : "右侧（更晚）"}。` : ""}主负责人总揽交付；协作人的工作内容、满意度与备注由主责填写。保存后按节点重算个人权重。</p>
      <div class="field"><label>交付成果</label><input id="nmDeliverable" value="${esc(draft.deliverable)}" ${locked ? "disabled" : ""} /></div>
      <div class="grid-2">
        <div class="field"><label>节点类型</label>
          <select id="nmKind" ${locked ? "disabled" : ""}>
            ${NODE_KINDS.map(
              (k) => `<option value="${esc(k.value)}" ${draft.kind === k.value ? "selected" : ""}>${esc(k.label)}</option>`
            ).join("")}
          </select>
        </div>
        <div class="field"><label>时间节点</label><input id="nmDate" type="date" value="${esc(draft.date || "")}" ${locked ? "disabled" : ""} /></div>
      </div>
      <div class="field"><label>状态</label>
        <select id="nmStatus" ${locked ? "disabled" : ""}>
          ${["pending", "in_progress", "done", "delayed"]
            .map((s) => `<option value="${s}" ${draft.status === s ? "selected" : ""}>${statusLabel(s)}</option>`)
            .join("")}
        </select>
      </div>
      ${
        needSchemeFile
          ? `<div class="section-card">
              <h4>方案文档</h4>
              <p class="hint">标为已完成前必须上传。支持 pdf、docx、png、jpg，点击文件名可预览。</p>
              ${
                locked
                  ? ""
                  : `<div class="file-pick">
                      <input id="nmFile" class="file-pick-input" type="file" accept=".pdf,.docx,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg,application/vnd.openxmlformats-officedocument.wordprocessingml.document" />
                      <button class="btn btn-ghost btn-sm" type="button" id="nmPick">选择文件</button>
                      <span class="file-pick-name" id="nmPickName">${pickedName ? esc(pickedName) : "未选择"}</span>
                      <button class="btn btn-primary btn-sm" type="button" id="nmUpload">上传</button>
                    </div>`
              }
              <div class="file-list" id="nmFileList">
                ${(draft.files || []).length
                  ? draft.files
                      .map(
                        (f) => `<div class="file-row">
                          <button type="button" class="evidence-link" data-preview="${esc(f.id)}">${esc(f.name)}</button>
                          <span class="file-meta">${esc((f.preview || "").toUpperCase())}${f.size ? ` · ${Math.round(f.size / 1024)}KB` : ""}</span>
                          ${locked ? "" : `<button class="btn btn-ghost btn-sm" type="button" data-del-file="${esc(f.id)}">删除</button>`}
                        </div>`
                      )
                      .join("")
                  : `<div class="hint">还没有方案文档，上传后才能保存为已完成</div>`}
              </div>
            </div>`
          : ""
      }
      <div class="field"><label>节点备注</label><textarea id="nmNote" ${locked ? "disabled" : ""}>${esc(draft.note || "")}</textarea></div>
      <div class="section-card">
        <h4>主负责人</h4>
        <div class="grid-2">
          <div class="field"><label>人员</label>
            <select id="nmLead" ${locked ? "disabled" : ""}>
              <option value="">未指定</option>
              ${state.users
                .map((u) => `<option value="${esc(u.id)}" ${u.id === leadId ? "selected" : ""}>${esc(u.displayName)}</option>`)
                .join("")}
            </select>
          </div>
          <div class="field"><label>职责简介</label><input id="nmLeadRole" value="${esc(draft.lead?.role || "")}" ${locked ? "disabled" : ""} placeholder="统筹 / 验收" /></div>
        </div>
      </div>
      <div class="section-card">
        <h4>协作分工台</h4>
        <div class="lead-gate">
          <label><input type="checkbox" id="nmActAsLead" ${actAsLead ? "checked" : ""} ${gateDisabled ? "disabled" : ""} /> 我是本节点主负责人（解锁：安排协作、满意度、协作备注）</label>
        </div>
        <div class="collab-list" id="nmCollabList">
          ${(draft.collaborators || []).length
            ? draft.collaborators
                .map(
                  (c, i) => `<div class="collab-card" data-ci="${i}">
              <header><strong>协作 ${i + 1}</strong>${canLead ? `<button class="btn btn-danger btn-sm" type="button" data-rm="${i}">移除</button>` : ""}</header>
              <div class="grid-2">
                <div class="field"><label>协作负责人</label>
                  <select data-ck="userId" ${canLead ? "" : "disabled"}>
                    <option value="">未指定</option>
                    ${state.users
                      .map((u) => `<option value="${esc(u.id)}" ${u.id === c.userId ? "selected" : ""}>${esc(u.displayName)}</option>`)
                      .join("")}
                  </select>
                </div>
                <div class="field"><label>职责简介</label><input data-ck="role" value="${esc(c.role || "")}" ${canLead ? "" : "disabled"} /></div>
              </div>
              <div class="field"><label>主责安排的工作内容</label><textarea data-ck="workContent" ${canLead ? "" : "disabled"}>${esc(c.workContent || "")}</textarea></div>
              <div class="field"><label>主责满意度评级</label>
                <div class="rating-row">
                  ${SATISFACTION.map(
                    (s) =>
                      `<button class="rate-btn ${Number(c.satisfaction) === s.value ? "active" : ""}" type="button" data-rate="${s.value}" data-ci="${i}" ${canLead ? "" : "disabled"}>${s.label}</button>`
                  ).join("")}
                </div>
              </div>
              <div class="field"><label>主责对协作人备注</label><textarea data-ck="leadNote" ${canLead ? "" : "disabled"}>${esc(c.leadNote || "")}</textarea></div>
            </div>`
                )
                .join("")
            : `<div class="hint">暂无协作人。主负责人勾选身份后可添加并安排工作。</div>`}
        </div>
        <button class="btn btn-ghost btn-sm" type="button" id="btnAddCollab" ${canLead ? "" : "disabled"}>+ 添加协作负责人</button>
      </div>
      <div class="field" id="delayFields" ${draft.status === "delayed" ? "" : "hidden"}>
        <label>延期原因（必填）</label>
        <textarea id="nmDelayReason" ${locked ? "disabled" : ""} placeholder="说明延期原因与影响…">${esc(draft.delayReason || "")}</textarea>
      </div>
      <div class="modal-actions">
        <button class="btn btn-ghost btn-sm" type="button" id="nmCancel">取消</button>
        ${!locked && !isNew ? `<button class="btn btn-danger btn-sm" type="button" id="nmDelete">删除节点</button>` : ""}
        ${!locked ? `<button class="btn btn-primary btn-sm" type="button" id="nmSave">保存节点</button>` : ""}
      </div>`;
    bind();
  };

  const read = () => {
    const deliverable = document.getElementById("nmDeliverable");
    if (!deliverable) return;
    draft.deliverable = deliverable.value.trim();
    draft.kind = document.getElementById("nmKind")?.value || draft.kind || "功能";
    draft.date = document.getElementById("nmDate").value;
    draft.status = document.getElementById("nmStatus").value;
    draft.note = document.getElementById("nmNote").value.trim();
    draft.delayReason = document.getElementById("nmDelayReason")?.value.trim() || "";
    const leadSel = document.getElementById("nmLead").value;
    const leadUser = state.users.find((u) => u.id === leadSel);
    draft.lead = {
      userId: leadSel,
      name: leadUser?.displayName || "",
      role: document.getElementById("nmLeadRole").value.trim(),
    };
    document.querySelectorAll("#nmCollabList .collab-card").forEach((card) => {
      const i = Number(card.getAttribute("data-ci"));
      const c = draft.collaborators[i];
      if (!c) return;
      const uid = card.querySelector('[data-ck="userId"]').value;
      const u = state.users.find((x) => x.id === uid);
      c.userId = uid;
      c.name = u?.displayName || "";
      c.role = card.querySelector('[data-ck="role"]').value.trim();
      c.workContent = card.querySelector('[data-ck="workContent"]').value.trim();
      c.leadNote = card.querySelector('[data-ck="leadNote"]').value.trim();
    });
  };

  const close = () => {
    modal.classList.remove("open");
    modal.setAttribute("aria-hidden", "true");
    modal.innerHTML = "";
    const drawerOpen = document.getElementById("drawer")?.classList.contains("open");
    if (!drawerOpen) overlay.classList.remove("open");
  };

  const save = async (remove) => {
    read();
    if (!remove) {
      if (!draft.date) return toast("请选择时间节点");
      if (!draft.deliverable) return toast("请填写交付成果");
      if (!draft.lead?.name) return toast("请选择主负责人");
      if (draft.status === "delayed" && !draft.delayReason) return toast("延期须填写原因");
      if (draft.status !== "delayed") draft.delayReason = "";
      if (draft.kind === "方案" && draft.status === "done") {
        if (isNew || draftMode) return toast("请先保存节点，再上传方案后才能标为已完成");
        if (!(draft.files || []).length) return toast("方案节点必须上传方案文档才能标为已完成");
      }
      for (const c of draft.collaborators) {
        if (!c.userId || !c.name) return toast("协作负责人不能为空");
      }
    }
    const sortNodes = (list) =>
      [...list].sort((a, b) => String(a.date || "").localeCompare(String(b.date || "")) || String(a.id || "").localeCompare(String(b.id || "")));
    if (draftMode) {
      const list = state.taskNodeDraft || [];
      let next = list;
      if (remove) next = list.filter((n) => n.id !== draft.id);
      else if (isNew && relativeTo && side) next = insertNodeBeside(list, draft, relativeTo, side);
      else if (isNew) next = [...list, draft];
      else next = list.map((n) => (n.id === draft.id ? draft : n));
      state.taskNodeDraft = sortNodes(next);
      close();
      paintTaskNodesInDrawer();
      return;
    }
    let next = [...(task.nodes || [])];
    if (remove) next = next.filter((n) => n.id !== draft.id);
    else if (isNew && relativeTo && side) next = insertNodeBeside(next, draft, relativeTo, side);
    else if (isNew) next = [...next, draft];
    else next = next.map((n) => (n.id === draft.id ? draft : n));
    try {
      await api.putTask(task.id, { nodes: sortNodes(next) });
      toast(remove ? "已删除节点" : "节点已保存，权重已按最新节点重算");
      close();
      await renderTimelineBody();
    } catch (e) {
      toast(e.message);
    }
  };

  const bind = () => {
    document.getElementById("nmStatus").onchange = () => {
      read();
      paint();
    };
    document.getElementById("nmKind").onchange = () => {
      read();
      paint();
    };
    const gate = document.getElementById("nmActAsLead");
    if (gate) {
      gate.onchange = (e) => {
        read();
        actAsLead = e.target.checked;
        paint();
      };
    }
    document.getElementById("nmCancel").onclick = close;
    const add = document.getElementById("btnAddCollab");
    if (add) {
      add.onclick = () => {
        read();
        draft.collaborators.push({
          id: nid("col"),
          userId: "",
          name: "",
          role: "",
          workContent: "",
          satisfaction: 0,
          leadNote: "",
        });
        paint();
      };
    }
    modal.querySelectorAll("[data-rm]").forEach((btn) => {
      btn.onclick = () => {
        read();
        draft.collaborators.splice(Number(btn.getAttribute("data-rm")), 1);
        paint();
      };
    });
    modal.querySelectorAll("[data-rate]").forEach((btn) => {
      btn.onclick = () => {
        read();
        const c = draft.collaborators[Number(btn.getAttribute("data-ci"))];
        if (c) c.satisfaction = Number(btn.getAttribute("data-rate"));
        paint();
      };
    });
    modal.querySelectorAll("[data-preview]").forEach((btn) => {
      btn.onclick = () => {
        const file = (draft.files || []).find((f) => f.id === btn.getAttribute("data-preview"));
        if (file) openFilePreview(file);
      };
    });
    modal.querySelectorAll("[data-del-file]").forEach((btn) => {
      btn.onclick = async () => {
        if (draft.kind === "方案" && draft.status === "done" && (draft.files || []).length <= 1) {
          return toast("已完成的方案节点至少保留一份方案文档");
        }
        try {
          const pack = await api.deleteNodeFile(btn.getAttribute("data-del-file"));
          draft.files = pack.files || [];
          toast("已删除附件");
          paint();
        } catch (e) {
          toast(e.message);
        }
      };
    });
    const pickBtn = document.getElementById("nmPick");
    const fileInput = document.getElementById("nmFile");
    if (pickBtn && fileInput) {
      pickBtn.onclick = () => fileInput.click();
      fileInput.onchange = () => {
        draft._pickedName = fileInput.files?.[0]?.name || "";
        const nameEl = document.getElementById("nmPickName");
        if (nameEl) nameEl.textContent = draft._pickedName || "未选择";
      };
    }
    const uploadBtn = document.getElementById("nmUpload");
    if (uploadBtn) {
      uploadBtn.onclick = async () => {
        read();
        if (!draft.deliverable) return toast("请先填写交付成果（用作节点文件夹名）");
        if (!state.projectId || !branchId) return toast("缺少项目或分枝上下文");
        const input = document.getElementById("nmFile");
        const file = input?.files?.[0];
        if (!file) return toast("请选择文件");
        const fd = new FormData();
        fd.append("file", file);
        fd.append("projectId", state.projectId);
        fd.append("branchId", branchId);
        fd.append("nodeName", draft.deliverable);
        if (task?.id) fd.append("taskId", task.id);
        uploadBtn.disabled = true;
        try {
          const pack = await api.uploadNodeFile(draft.id, fd);
          draft.files = pack.files || [];
          draft.kind = "方案";
          draft._pickedName = "";
          toast("方案已上传");
          paint();
        } catch (e) {
          toast(e.message);
          uploadBtn.disabled = false;
        }
      };
    }
    document.getElementById("nmDelete")?.addEventListener("click", () => save(true));
    document.getElementById("nmSave")?.addEventListener("click", () => save(false));
  };

  (async () => {
    await refreshFiles();
    paint();
    modal.classList.add("open");
    modal.setAttribute("aria-hidden", "false");
    overlay.classList.add("open");
    overlay.onclick = (e) => {
      if (e.target === overlay) close();
    };
  })();
}

function openTaskDrawer(taskId) {
  const t = taskId ? state.tasks.find((x) => x.id === taskId) : null;
  const drawer = document.getElementById("drawer");
  const overlay = document.getElementById("overlay");
  const branchId = state.filterBranchId || t?.branchId;
  const branchTitle = state.branches.find((b) => b.id === branchId)?.title || "当前枝";
  if (!branchId) return toast("请从项目结构双击枝进入后再建任务");
  document.getElementById("drawerTitle").textContent = t ? "编辑任务" : "新建任务";
  if (!t) state.taskNodeDraft = [];
  document.getElementById("drawerBody").innerHTML = `
    <div class="hint">挂在「${esc(branchTitle)}」，不可改挂到其他枝。</div>
    <div class="field"><label>标题</label><input id="tkTitle" value="${esc(t?.title || "")}" ${t?.sealed ? "disabled" : ""} /></div>
    <div class="field"><label>说明</label><textarea id="tkDesc" ${t?.sealed ? "disabled" : ""}>${esc(t?.description || "")}</textarea></div>
    <div class="grid-2">
      <div class="field"><label>开始时间</label><input id="tkStart" type="date" value="${esc(t?.startDate || "")}" ${t?.sealed ? "disabled" : ""} required /></div>
      <div class="field"><label>结束时间</label><input id="tkEnd" type="date" value="${esc(t?.endDate || "")}" ${t?.sealed ? "disabled" : ""} required /></div>
    </div>
    ${
      t
        ? `<div class="hint">节点在时间线上单击编辑：交付成果、主责、协作满意度、延期原因。封存后只能查看。改完即按节点重算个人权重。</div>`
        : `<div class="section-card">
            <h4>节点</h4>
            <div id="tkNodeList"></div>
            <button class="btn btn-ghost btn-sm" type="button" id="btnAddNode">+ 节点</button>
          </div>`
    }`;
  document.getElementById("drawerFoot").innerHTML = `
    ${t ? `<button class="btn btn-danger btn-sm" id="tkDel">删除</button>` : "<span></span>"}
    <div class="right">
      <button class="btn btn-ghost btn-sm" id="tkCancel">取消</button>
      <button class="btn btn-primary btn-sm" id="tkSave">保存</button>
    </div>`;
  drawer.classList.add("open");
  overlay.classList.add("open");
  const close = () => {
    drawer.classList.remove("open");
    overlay.classList.remove("open");
  };
  document.getElementById("btnCloseDrawer").onclick = close;
  document.getElementById("tkCancel").onclick = close;
  overlay.onclick = (e) => {
    if (e.target === overlay && !document.getElementById("nodeModal")?.classList.contains("open")) close();
  };
  const addNode = document.getElementById("btnAddNode");
  if (addNode) {
    paintTaskNodesInDrawer();
    addNode.onclick = () => openNodeModal(null, null);
  }
  document.getElementById("tkSave").onclick = async () => {
    const startDate = document.getElementById("tkStart").value;
    const endDate = document.getElementById("tkEnd").value;
    const payload = {
      title: document.getElementById("tkTitle").value.trim(),
      description: document.getElementById("tkDesc").value,
      startDate,
      endDate,
    };
    if (!t) {
      payload.branchId = branchId;
      payload.nodes = state.taskNodeDraft || [];
    }
    if (!payload.title) return toast("标题必填");
    if (!startDate) return toast("开始时间必填");
    if (!endDate) return toast("结束时间必填");
    if (endDate < startDate) return toast("结束时间不能早于开始时间");
    try {
      if (t) await api.putTask(t.id, payload);
      else await api.createTask(state.projectId, payload);
      toast("已保存");
      close();
      renderTimelineBody();
    } catch (e) {
      toast(e.message);
    }
  };
  const del = document.getElementById("tkDel");
  if (del) {
    del.onclick = async () => {
      await api.deleteTask(t.id);
      toast("已删除");
      close();
      renderTimelineBody();
    };
  }
}

function workEmptyHtml(text) {
  return `<div class="wp-empty"><strong>${esc(text)}</strong></div>`;
}

function workPeopleOptions(selectedId) {
  const current = selectedId || state.user?.id || "";
  return (state.users || [])
    .map(
      (u) =>
        `<option value="${esc(u.id)}" ${u.id === current ? "selected" : ""}>${esc(u.displayName)}</option>`
    )
    .join("");
}

function workFindFile(fileId) {
  const pools = [];
  if (state.workDetail) pools.push(state.workDetail);
  for (const item of state.workPack?.items || []) pools.push(item);
  for (const item of pools) {
    const file = (item.files || []).find((f) => f.id === fileId);
    if (file) return file;
  }
  return null;
}

function workResultBits(item) {
  if (item.outputKind === "scheme") {
    if (!(item.files || []).length) return `<span>还没有文件</span>`;
    return item.files
      .map((f) => `<button type="button" class="wp-link" data-wp-file="${esc(f.id)}">${esc(f.name)}</button>`)
      .join("");
  }
  if (item.resultUrl) {
    const label = item.outputKind === "demo" ? "代码链接" : "测试地址";
    return `<a class="wp-link" href="${esc(item.resultUrl)}" target="_blank" rel="noreferrer">${label}</a>`;
  }
  return `<span>${esc(item.outputText || "")}</span>`;
}

function workRowHtml(item) {
  return `<button type="button" class="wp-row" data-wp-open="${esc(item.id)}">
    <strong>${esc(item.title)}</strong>
    <span>${esc(item.assigneeName)} · ${esc(item.hours)} 小时 · ${esc(item.outputLabel)}</span>
    <em class="${item.status === "done" ? "is-done" : ""}">${esc(item.statusLabel)}</em>
  </button>`;
}

function workMindHtml(items) {
  const groups = new Map();
  for (const item of items || []) {
    const key = item.assigneeId || item.assigneeName || "未指定";
    if (!groups.has(key)) groups.set(key, { name: item.assigneeName || "未指定", items: [] });
    groups.get(key).items.push(item);
  }
  if (!groups.size) return workEmptyHtml("这一周还没有计划");
  const rootLabel = state.workPack?.isCurrent ? "本周" : state.workPack?.label || "本周";
  const people = [...groups.values()]
    .map(
      (group) => `<div class="wp-person">
        <div class="wp-who">${esc(group.name)}</div>
        <div class="wp-leaves">
          ${group.items
            .map(
              (item) => `<div class="wp-leaf" data-wp-open="${esc(item.id)}">
                <strong>${esc(item.title)}</strong>
                <span>${esc(item.statusLabel)} · ${esc(item.outputLabel)} · ${esc(item.hours)} 小时</span>
                <div class="wp-leaf-result">${workResultBits(item)}</div>
              </div>`
            )
            .join("")}
        </div>
      </div>`
    )
    .join("");
  return `<div class="wp-mind"><div class="wp-mind-root">${esc(rootLabel)}</div><div class="wp-mind-people">${people}</div></div>`;
}

function workProjectHtml(items) {
  if (!items?.length) return workEmptyHtml("还没有项目计划");
  if (state.workScope !== "all") return items.map(workRowHtml).join("");
  const groups = new Map();
  for (const item of items) {
    const name = item.projectName || "未填写项目";
    if (!groups.has(name)) groups.set(name, []);
    groups.get(name).push(item);
  }
  return [...groups.entries()]
    .map(
      ([name, list]) =>
        `<section class="wp-group"><h4>${esc(name)}</h4>${list.map(workRowHtml).join("")}</section>`
    )
    .join("");
}

function workFormHtml() {
  const project = state.workTab === "project";
  return `<form class="wp-form" id="wpForm">
    ${
      project
        ? `<div class="field"><label>所属项目</label>
            <input id="wpProject" list="wpProjects" placeholder="这个计划属于哪个项目" />
            <datalist id="wpProjects">${(state.projects || [])
              .map((p) => `<option value="${esc(p.name)}"></option>`)
              .join("")}</datalist>
          </div>`
        : ""
    }
    <div class="field"><label>什么事</label><input id="wpTitle" /></div>
    <div class="field"><label>谁来做</label><select id="wpWho">${workPeopleOptions()}</select></div>
    <div class="field"><label>计划工时</label><input id="wpHours" type="number" min="0.5" max="200" step="0.5" placeholder="小时" /></div>
    <div class="field"><label>产出结果</label>
      <select id="wpKind">
        <option value="scheme">方案</option>
        <option value="demo">demo</option>
        <option value="feature">功能</option>
      </select>
      <textarea id="wpOutput" placeholder="做成什么样"></textarea>
    </div>
    <div class="wp-form-actions">
      <button class="btn btn-ghost btn-sm" type="button" id="wpFormCancel">取消</button>
      <button class="btn btn-primary btn-sm" type="submit">确认</button>
    </div>
  </form>`;
}

function workDetailHtml(item) {
  const files = (item.files || [])
    .map(
      (f) => `<div class="wp-file">
        <button type="button" class="wp-link" data-wp-file="${esc(f.id)}">${esc(f.name)}</button>
        ${
          item.status === "open"
            ? `<button type="button" class="btn btn-ghost btn-sm" data-wp-del-file="${esc(f.id)}">删除</button>`
            : ""
        }
      </div>`
    )
    .join("");
  let action = "";
  if (item.status === "open" && item.outputKind === "scheme") {
    action = `<div class="field">
      <label>方案文件</label>
      <div class="wp-upload">
        <input id="wpFile" type="file" accept=".pdf,.docx,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg" />
        <button class="btn btn-ghost btn-sm" type="button" id="wpUpload">上传</button>
      </div>
      <div class="wp-files">${files}</div>
      <button class="btn btn-primary btn-sm" type="button" id="wpDone">完成</button>
    </div>`;
  } else if (item.status === "open") {
    const label = item.outputKind === "demo" ? "代码链接" : "测试地址";
    action = `<div class="field">
      <label>${label}</label>
      <input id="wpUrl" placeholder="https://" />
      <button class="btn btn-primary btn-sm" type="button" id="wpDone">完成</button>
    </div>`;
  } else if (item.outputKind === "scheme") {
    action = `<div class="wp-files">${files}</div>`;
  } else if (item.resultUrl) {
    const label = item.outputKind === "demo" ? "代码链接" : "测试地址";
    action = `<p><a class="wp-link" href="${esc(item.resultUrl)}" target="_blank" rel="noreferrer">${label}</a></p>`;
  }
  return `<button class="btn btn-ghost btn-sm" type="button" id="wpBack">返回列表</button>
    <div class="wp-detail">
      <h4>${esc(item.title)}</h4>
      <p>谁来做：${esc(item.assigneeName)}</p>
      <p>计划工时：${esc(item.hours)} 小时</p>
      <p>产出：${esc(item.outputLabel)} · ${esc(item.outputText)}</p>
      <p>状态：${esc(item.statusLabel)}</p>
      ${item.projectName ? `<p>所属项目：${esc(item.projectName)}</p>` : ""}
      ${action}
    </div>`;
}

function workBodyHtml() {
  if (state.workForm) return workFormHtml();
  if (state.workDetailId) {
    return state.workDetail ? workDetailHtml(state.workDetail) : workEmptyHtml("正在打开");
  }
  const items = state.workPack?.items || [];
  if (state.workTab === "project") return workProjectHtml(items);
  if (state.workScope === "all" && isSuper()) return workMindHtml(items);
  if (!items.length) return workEmptyHtml("这一周还没有计划");
  return items.map(workRowHtml).join("");
}

function workToolsHtml() {
  if (state.workDetailId || state.workForm) return "";
  const pack = state.workPack || {};
  const scope = isSuper()
    ? `<div class="wp-scope">
        <button type="button" class="duty-tab ${state.workScope === "mine" ? "active" : ""}" data-wp-scope="mine">我的</button>
        <button type="button" class="duty-tab ${state.workScope === "all" ? "active" : ""}" data-wp-scope="all">全员</button>
      </div>`
    : "";
  if (state.workTab === "project") {
    return `<div class="wp-tools">${scope}<button class="btn btn-primary btn-sm" type="button" id="wpAdd">新增</button></div>`;
  }
  const label = pack.label ? `${pack.label}${pack.isCurrent ? " · 本周" : ""}` : "本周";
  return `<div class="wp-tools">
    <button class="btn btn-ghost btn-sm" type="button" id="wpPrev">上一周</button>
    <strong class="wp-week">${esc(label)}</strong>
    <button class="btn btn-ghost btn-sm" type="button" id="wpNext">下一周</button>
    ${scope}
    <button class="btn btn-primary btn-sm" type="button" id="wpAdd">新增</button>
  </div>`;
}

async function refreshWork() {
  try {
    if (state.workDetailId) {
      state.workDetail = (await api.workItem(state.workDetailId)).item;
    } else if (state.workTab === "project") {
      state.workPack = await api.workProjects(state.workScope);
    } else {
      state.workPack = await api.workWeek(state.workWeek, state.workScope);
      if (state.workPack?.weekKey) state.workWeek = state.workPack.weekKey;
    }
  } catch (err) {
    toast(err.message);
  }
  paintWork();
}

function paintWork() {
  if (!state.workOpen) return;
  const modal = document.getElementById("projectModal");
  const overlay = document.getElementById("overlay");
  if (!modal || !overlay) return;
  modal.className = "modal work-modal open";
  overlay.className = "overlay open";
  modal.innerHTML = `
    <div class="audit-head">
      <h3>工作计划</h3>
      <button class="btn btn-ghost btn-sm" id="wpClose" type="button">关闭</button>
    </div>
    <div class="duty-tabs">
      <button class="duty-tab ${state.workTab === "week" ? "active" : ""}" type="button" data-wp-tab="week">每周计划</button>
      <button class="duty-tab ${state.workTab === "project" ? "active" : ""}" type="button" data-wp-tab="project">项目计划</button>
    </div>
    ${workToolsHtml()}
    <div class="wp-body">${workBodyHtml()}</div>`;
  const close = () => {
    state.workOpen = false;
    state.workDetailId = "";
    state.workDetail = null;
    state.workForm = false;
    modal.className = "modal";
    modal.innerHTML = "";
    overlay.className = "overlay";
    overlay.onclick = null;
  };
  document.getElementById("wpClose").onclick = close;
  overlay.onclick = close;
  modal.querySelectorAll("[data-wp-tab]").forEach((btn) => {
    btn.onclick = () => {
      state.workTab = btn.getAttribute("data-wp-tab") || "week";
      state.workDetailId = "";
      state.workDetail = null;
      state.workForm = false;
      state.workScope = "mine";
      if (state.workTab === "week") state.workWeek = "";
      refreshWork();
    };
  });
  modal.querySelectorAll("[data-wp-scope]").forEach((btn) => {
    btn.onclick = () => {
      state.workScope = btn.getAttribute("data-wp-scope") || "mine";
      refreshWork();
    };
  });
  const prev = document.getElementById("wpPrev");
  const next = document.getElementById("wpNext");
  if (prev) {
    prev.onclick = () => {
      state.workWeek = state.workPack?.prev || "";
      refreshWork();
    };
  }
  if (next) {
    next.onclick = () => {
      state.workWeek = state.workPack?.next || "";
      refreshWork();
    };
  }
  const add = document.getElementById("wpAdd");
  if (add) {
    add.onclick = () => {
      state.workForm = true;
      state.workDetailId = "";
      paintWork();
    };
  }
  const back = document.getElementById("wpBack");
  if (back) {
    back.onclick = () => {
      state.workDetailId = "";
      state.workDetail = null;
      refreshWork();
    };
  }
  const cancel = document.getElementById("wpFormCancel");
  if (cancel) cancel.onclick = () => {
    state.workForm = false;
    paintWork();
  };
  const form = document.getElementById("wpForm");
  if (form) {
    form.onsubmit = async (e) => {
      e.preventDefault();
      const payload = {
        kind: state.workTab === "project" ? "project" : "week",
        weekKey: state.workWeek,
        projectName: document.getElementById("wpProject")?.value?.trim() || "",
        title: document.getElementById("wpTitle").value.trim(),
        assigneeId: document.getElementById("wpWho").value,
        hours: document.getElementById("wpHours").value,
        outputKind: document.getElementById("wpKind").value,
        outputText: document.getElementById("wpOutput").value.trim(),
      };
      try {
        await api.createWorkItem(payload);
        state.workForm = false;
        toast("已记下");
        await refreshWork();
      } catch (err) {
        toast(err.message);
      }
    };
  }
  modal.querySelectorAll("[data-wp-open]").forEach((el) => {
    el.onclick = (e) => {
      if (e.target.closest("[data-wp-file], a")) return;
      state.workDetailId = el.getAttribute("data-wp-open");
      state.workForm = false;
      refreshWork();
    };
  });
  modal.querySelectorAll("[data-wp-file]").forEach((btn) => {
    btn.onclick = (e) => {
      e.stopPropagation();
      const file = workFindFile(btn.getAttribute("data-wp-file"));
      if (!file) return;
      openFilePreview(file, {
        url: api.workFileUrl(file.id),
        onClose: () => paintWork(),
      });
    };
  });
  modal.querySelectorAll("[data-wp-del-file]").forEach((btn) => {
    btn.onclick = async () => {
      try {
        state.workDetail = (await api.deleteWorkFile(btn.getAttribute("data-wp-del-file"))).item;
        paintWork();
      } catch (err) {
        toast(err.message);
      }
    };
  });
  const upload = document.getElementById("wpUpload");
  if (upload) {
    upload.onclick = async () => {
      const picked = document.getElementById("wpFile")?.files?.[0];
      if (!picked) return toast("请选择文件");
      const body = new FormData();
      body.append("file", picked);
      try {
        state.workDetail = (await api.uploadWorkFile(state.workDetailId, body)).item;
        paintWork();
      } catch (err) {
        toast(err.message);
      }
    };
  }
  const done = document.getElementById("wpDone");
  if (done) {
    done.onclick = async () => {
      try {
        state.workDetail = (await api.completeWorkItem(state.workDetailId, document.getElementById("wpUrl")?.value || "")).item;
        toast("已完成");
        paintWork();
      } catch (err) {
        toast(err.message);
      }
    };
  }
}

async function openWorkPlan() {
  state.workOpen = true;
  state.workTab = "week";
  state.workScope = "mine";
  state.workWeek = "";
  state.workDetailId = "";
  state.workDetail = null;
  state.workForm = false;
  const drawer = document.getElementById("drawer");
  if (drawer?.classList.contains("open")) {
    drawer.classList.remove("open");
    drawer.setAttribute("aria-hidden", "true");
  }
  await refreshWork();
}

boot();

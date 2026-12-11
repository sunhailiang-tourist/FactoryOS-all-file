/**
 * 前端 API 客户端
 * 会话令牌放在 sessionStorage：每个浏览器标签独立，可同时登录不同账号
 */
const TOKEN_KEY = "devplan_sid";

export function getToken() {
  try {
    return sessionStorage.getItem(TOKEN_KEY) || "";
  } catch {
    return "";
  }
}

export function setToken(token) {
  try {
    if (token) sessionStorage.setItem(TOKEN_KEY, token);
    else sessionStorage.removeItem(TOKEN_KEY);
  } catch {
    /* 隐私模式可能禁存储 */
  }
}

async function req(path, opts = {}) {
  const headers = { ...(opts.headers || {}) };
  if (opts.body != null && !(opts.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(`/api${path}`, {
    credentials: "include",
    headers,
    ...opts,
    body:
      opts.body == null
        ? undefined
        : opts.body instanceof FormData
          ? opts.body
          : JSON.stringify(opts.body),
  });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401) setToken("");
  if (!res.ok) throw new Error(data.error || `请求失败 ${res.status}`);
  return data;
}

function remember(data) {
  if (data?.token) setToken(data.token);
  return data;
}

export const api = {
  health: () => req("/health"),
  bootstrap: () => req("/bootstrap"),
  setup: async (body) => remember(await req("/auth/setup", { method: "POST", body })),
  login: async (body) => remember(await req("/auth/login", { method: "POST", body })),
  logout: async () => {
    try {
      return await req("/auth/logout", { method: "POST", body: {} });
    } finally {
      setToken("");
    }
  },
  me: () => req("/auth/me"),
  changePassword: (body) => req("/auth/change-password", { method: "POST", body }),
  users: () => req("/users"),
  createUser: (body) => req("/users", { method: "POST", body }),
  patchUser: (id, body) => req(`/users/${id}`, { method: "PATCH", body }),
  deleteUser: (id) => req(`/users/${id}`, { method: "DELETE" }),
  projects: () => req("/projects"),
  createProject: (body) => req("/projects", { method: "POST", body }),
  patchProject: (id, body) => req(`/projects/${id}`, { method: "PATCH", body }),
  branches: (projectId) => req(`/projects/${projectId}/branches`),
  reorderBranches: (projectId, body) =>
    req(`/projects/${projectId}/branch-order`, { method: "PUT", body }),
  createBranchLink: (projectId, body) =>
    req(`/projects/${projectId}/branch-links`, { method: "POST", body }),
  patchBranchLink: (id, body) => req(`/branch-links/${id}`, { method: "PATCH", body }),
  addBranchLinkInterface: (id, body) =>
    req(`/branch-links/${id}/interfaces`, { method: "POST", body }),
  deleteBranchLinkInterface: (linkId, id) =>
    req(`/branch-links/${linkId}/interfaces/${id}`, { method: "DELETE" }),
  removeBranchLink: (id, body) => req(`/branch-links/${id}/remove`, { method: "POST", body }),
  createBranch: (projectId, body) => req(`/projects/${projectId}/branches`, { method: "POST", body }),
  patchBranch: (id, body) => req(`/branches/${id}`, { method: "PATCH", body }),
  approveBranch: (id) => req(`/branches/${id}/approve`, { method: "POST", body: {} }),
  deleteBranch: (id) => req(`/branches/${id}`, { method: "DELETE" }),
  weekly: (branchId) => req(`/branches/${branchId}/weekly`),
  putWeekly: (branchId, weekKey, body) =>
    req(`/branches/${branchId}/weekly/${weekKey}`, { method: "PUT", body }),
  myAssists: () => req("/assists/mine"),
  createAssist: (body) => req("/assists", { method: "POST", body }),
  patchAssist: (id, body) => req(`/assists/${id}`, { method: "PATCH", body }),
  tasks: (projectId, branchId) =>
    req(`/projects/${projectId}/tasks${branchId ? `?branchId=${encodeURIComponent(branchId)}` : ""}`),
  createTask: (projectId, body) => req(`/projects/${projectId}/tasks`, { method: "POST", body }),
  putTask: (id, body) => req(`/tasks/${id}`, { method: "PUT", body }),
  deleteTask: (id) => req(`/tasks/${id}`, { method: "DELETE" }),
  contribution: (projectId) =>
    req(`/stats/contribution${projectId ? `?projectId=${encodeURIComponent(projectId)}` : ""}`),
  weightLedger: (projectId) =>
    req(`/stats/weight?projectId=${encodeURIComponent(projectId)}`),
  suggestions: (projectId) => req(`/projects/${projectId}/suggestions`),
  createSuggestion: (projectId, body) =>
    req(`/projects/${projectId}/suggestions`, { method: "POST", body }),
  adoptSuggestion: (id) => req(`/suggestions/${id}/adopt`, { method: "POST", body: {} }),
  rejectSuggestion: (id, reason) =>
    req(`/suggestions/${id}/reject`, { method: "POST", body: { reason } }),
  ackRejectSuggestion: (id) => req(`/suggestions/${id}/ack-reject`, { method: "POST", body: {} }),
  listNodeFiles: (nodeId) => req(`/nodes/${nodeId}/files`),
  uploadNodeFile: (nodeId, formData) =>
    req(`/nodes/${nodeId}/files`, { method: "POST", body: formData }),
  deleteNodeFile: (id) => req(`/node-files/${id}`, { method: "DELETE" }),
  auditEvents: (query = {}) => {
    const params = new URLSearchParams();
    if (query.scope) params.set("scope", query.scope);
    if (query.action) params.set("action", query.action);
    if (query.userId) params.set("userId", query.userId);
    if (query.beforeAt) params.set("beforeAt", query.beforeAt);
    if (query.beforeId) params.set("beforeId", query.beforeId);
    if (query.limit) params.set("limit", String(query.limit));
    const q = params.toString();
    return req(`/audit/events${q ? `?${q}` : ""}`);
  },
  duties: () => req("/duties"),
  acceptDuty: (id) => req(`/duties/${id}/accept`, { method: "POST", body: {} }),
  rejectDuty: (id, reason) => req(`/duties/${id}/reject`, { method: "POST", body: { reason } }),
  finishDuty: (id) => req(`/duties/${id}/finish`, { method: "POST", body: {} }),
  confirmDuty: (id) => req(`/duties/${id}/confirm`, { method: "POST", body: {} }),
  openDuty: (id) => req(`/duties/${id}/open`, { method: "POST", body: {} }),
  nodeFileUrl: (id) => {
    const token = getToken();
    return `/api/node-files/${id}/content${token ? `?access_token=${encodeURIComponent(token)}` : ""}`;
  },
  workWeek: (week, scope) => {
    const params = new URLSearchParams();
    if (week) params.set("week", week);
    if (scope) params.set("scope", scope);
    const q = params.toString();
    return req(`/work/week${q ? `?${q}` : ""}`);
  },
  workProjects: (scope) => req(`/work/projects${scope ? `?scope=${encodeURIComponent(scope)}` : ""}`),
  workItem: (id) => req(`/work/items/${id}`),
  createWorkItem: (body) => req("/work/items", { method: "POST", body }),
  completeWorkItem: (id, url) => req(`/work/items/${id}/done`, { method: "POST", body: { url: url || "" } }),
  uploadWorkFile: (id, formData) => req(`/work/items/${id}/files`, { method: "POST", body: formData }),
  deleteWorkFile: (id) => req(`/work/files/${id}`, { method: "DELETE" }),
  workFileUrl: (id) => {
    const token = getToken();
    return `/api/work/files/${id}/content${token ? `?access_token=${encodeURIComponent(token)}` : ""}`;
  },
};

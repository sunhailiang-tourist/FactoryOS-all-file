/**
 * API 信封客户端（健壮：HTTP 非 JSON / 非 2xx 可读）。
 */
import { ARW_STATUS_CODES } from "../generated/statusCodes";

export type Envelope<T> = {
  code: string;
  message: string;
  data: T;
  request_id: string;
};

const ACTOR_KEY = "arw_actor_id";

export function getActorId(): string {
  return localStorage.getItem(ACTOR_KEY) || "actor_it";
}

export function setActorId(id: string): void {
  localStorage.setItem(ACTOR_KEY, id);
}

async function parseEnvelope<T>(res: Response): Promise<Envelope<T>> {
  const text = await res.text();
  let body: Envelope<T> | null = null;
  if (text) {
    try {
      body = JSON.parse(text) as Envelope<T>;
    } catch {
      body = null;
    }
  }
  if (body && typeof body.code === "string") {
    if (!res.ok && body.code === "ARW_OK") {
      return {
        ...body,
        code: "ARW_INTERNAL",
        message: body.message || `HTTP ${res.status}`,
      };
    }
    return body;
  }
  return {
    code: res.ok ? "ARW_INTERNAL" : "ARW_TARGET_UNREACHABLE",
    message: text
      ? `HTTP ${res.status}: ${text.slice(0, 240)}`
      : `HTTP ${res.status}（无响应体）`,
    data: null as T,
    request_id: "",
  };
}

export async function getJson<T>(path: string): Promise<Envelope<T>> {
  const res = await fetch(path, { headers: { "X-Actor-Id": getActorId() } });
  return parseEnvelope<T>(res);
}

export async function postJson<T>(
  path: string,
  body: unknown,
  opts?: { signal?: AbortSignal; timeoutMs?: number },
): Promise<Envelope<T>> {
  const timeoutMs = opts?.timeoutMs;
  const ctrl = timeoutMs && timeoutMs > 0 ? new AbortController() : null;
  const external = opts?.signal;
  let timer: ReturnType<typeof setTimeout> | undefined;
  if (ctrl && timeoutMs) {
    timer = setTimeout(() => ctrl.abort(), timeoutMs);
  }
  const onAbort = () => ctrl?.abort();
  if (external && ctrl) {
    if (external.aborted) ctrl.abort();
    else external.addEventListener("abort", onAbort, { once: true });
  }
  try {
    const res = await fetch(path, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Actor-Id": getActorId(),
      },
      body: JSON.stringify(body),
      signal: ctrl?.signal ?? external,
    });
    return await parseEnvelope<T>(res);
  } catch (e) {
    if (e instanceof DOMException && e.name === "AbortError") {
      return {
        code: "ARW_UPSTREAM_TIMEOUT",
        message: `请求超时（>${timeoutMs || "?"}ms），后端可能卡住或未响应`,
        data: null as T,
        request_id: "",
      };
    }
    throw e;
  } finally {
    if (timer) clearTimeout(timer);
    if (external && ctrl) external.removeEventListener("abort", onAbort);
  }
}

export async function patchJson<T>(path: string, body: unknown): Promise<Envelope<T>> {
  const res = await fetch(path, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      "X-Actor-Id": getActorId(),
    },
    body: JSON.stringify(body),
  });
  return parseEnvelope<T>(res);
}

export async function putJson<T>(path: string, body: unknown): Promise<Envelope<T>> {
  const res = await fetch(path, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      "X-Actor-Id": getActorId(),
    },
    body: JSON.stringify(body),
  });
  return parseEnvelope<T>(res);
}

export async function deleteJson<T>(path: string): Promise<Envelope<T>> {
  const res = await fetch(path, {
    method: "DELETE",
    headers: { "X-Actor-Id": getActorId() },
  });
  return parseEnvelope<T>(res);
}

export async function fetchHealth(): Promise<Envelope<{ status: string }>> {
  return getJson("/health");
}

export function isOk(code: string): boolean {
  return code === ARW_STATUS_CODES.ARW_OK || code === ARW_STATUS_CODES.ARW_ACCEPTED;
}

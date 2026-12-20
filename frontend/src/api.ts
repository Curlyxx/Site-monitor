const BASE: string = import.meta.env.VITE_API_URL ?? "";

export interface Monitor {
  id: number;
  name: string;
  url: string;
  interval_seconds: number;
  is_active: boolean;
  is_up: boolean | null;
  last_checked_at: string | null;
  created_at: string;
}

export interface MonitorInput {
  name: string;
  url: string;
  interval_seconds: number;
}

export type MonitorUpdate = Partial<MonitorInput & { is_active: boolean }>;

export interface CheckResult {
  id: number;
  ok: boolean;
  status_code: number | null;
  latency_ms: number | null;
  error: string | null;
  checked_at: string;
}

export interface MonitorStats {
  hours: number;
  total_checks: number;
  failed_checks: number;
  uptime_percent: number | null;
  avg_latency_ms: number | null;
}

export const getToken = (): string | null => localStorage.getItem("token");
export const setToken = (t: string | null): void => {
  if (t) localStorage.setItem("token", t);
  else localStorage.removeItem("token");
};

interface Options {
  method?: string;
  body?: unknown;
  form?: Record<string, string>;
}

async function request<T>(path: string, { method = "GET", body, form }: Options = {}): Promise<T> {
  const headers: Record<string, string> = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  let payload: BodyInit | undefined;
  if (form) {
    payload = new URLSearchParams(form);
  } else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }

  const res = await fetch(`${BASE}/api${path}`, { method, headers, body: payload });

  if (res.status === 401 && token) {
    setToken(null);
    window.location.assign("/login");
  }
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    const d = data.detail;
    const text = Array.isArray(d)
      ? d.map((x: { loc: (string | number)[]; msg: string }) => `${x.loc.slice(1).join(".")}: ${x.msg}`).join(" | ")
      : typeof d === "string" ? d : `Error ${res.status}`;
    throw new Error(text);
  }
  return (res.status === 204 ? null : await res.json()) as T;
}

export const api = {
  login: (email: string, password: string) =>
    request<{ access_token: string }>("/auth/login", { method: "POST", form: { username: email, password } }),
  register: (email: string, password: string) =>
    request<unknown>("/auth/register", { method: "POST", body: { email, password } }),
  listMonitors: () => request<Monitor[]>("/monitors"),
  createMonitor: (data: MonitorInput) => request<Monitor>("/monitors", { method: "POST", body: data }),
  updateMonitor: (id: number, data: MonitorUpdate) =>
    request<Monitor>(`/monitors/${id}`, { method: "PATCH", body: data }),
  deleteMonitor: (id: number) => request<null>(`/monitors/${id}`, { method: "DELETE" }),
  results: (id: string) => request<CheckResult[]>(`/monitors/${id}/results`),
  stats: (id: string) => request<MonitorStats>(`/monitors/${id}/stats`),
};
const BASE_URL = "/api/v1";

export function getAuthToken(): string | null {
  return localStorage.getItem("meridian_token");
}

export function setAuthToken(token: string | null): void {
  if (token) {
    localStorage.setItem("meridian_token", token);
  } else {
    localStorage.removeItem("meridian_token");
  }
}

export async function apiFetch<T = any>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getAuthToken();
  const headers = new Headers(options.headers || {});
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const res = await fetch(`${BASE_URL}${path}`, { ...options, headers });
  if (!res.ok) {
    if (res.status === 401 && !path.startsWith("/auth/login") && !path.startsWith("/auth/register")) {
      setAuthToken(null);
      window.dispatchEvent(new CustomEvent("meridian:auth-expired"));
    }
    let detail = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch {
      // ignore
    }
    throw new Error(detail);
  }
  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/json")) {
    return res.json();
  }
  return (await res.text()) as unknown as T;
}

import { API_BASE_URL } from "@/config/env";
import { getCookie } from "@/utils/cn";

export class ApiError extends Error {
  status: number;
  code: string;
  details: Record<string, unknown>;

  constructor(message: string, status: number, code = "api_error", details: Record<string, unknown> = {}) {
    super(message);
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

let inMemoryBearerToken: string | null = null;
let inMemoryGuestToken: string | null = null;

export function setAuthToken(token: string | null) {
  inMemoryBearerToken = token;
}

export function setGuestToken(token: string | null) {
  inMemoryGuestToken = token;
  if (typeof window !== "undefined") {
    if (token) window.localStorage.setItem("dubloop_guest_token", token);
    else window.localStorage.removeItem("dubloop_guest_token");
  }
}

export function getGuestToken(): string | null {
  if (inMemoryGuestToken) return inMemoryGuestToken;
  if (typeof window !== "undefined") {
    inMemoryGuestToken = window.localStorage.getItem("dubloop_guest_token");
  }
  return inMemoryGuestToken;
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const url = `${API_BASE_URL}${path.startsWith("/") ? path : `/${path}`}`;
  const method = (options.method || "GET").toUpperCase();
  const headers = new Headers(options.headers || {});

  if (!headers.has("Content-Type") && options.body && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  if (inMemoryBearerToken && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${inMemoryBearerToken}`);
  }

  const guestToken = getGuestToken();
  if (guestToken && !headers.has("X-Guest-Token")) {
    headers.set("X-Guest-Token", guestToken);
  }

  if (["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
    const csrf = getCookie("dubloop_csrf_token");
    if (csrf && !headers.has("X-CSRF-Token")) {
      headers.set("X-CSRF-Token", csrf);
    }
  }

  const response = await fetch(url, {
    ...options,
    method,
    headers,
    credentials: "include",
    cache: "no-store",
  });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    let code = "http_error";
    let details: Record<string, unknown> = {};
    try {
      const data = (await response.json()) as {
        error?: { message?: string; code?: string; details?: Record<string, unknown> };
        detail?: string;
      };
      if (data.error?.message) {
        message = data.error.message;
        code = data.error.code || code;
        details = data.error.details || {};
      } else if (data.detail) {
        message = String(data.detail);
      }
    } catch {
      // ignore non-JSON body
    }
    throw new ApiError(message, response.status, code, details);
  }

  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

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

const REQUEST_TIMEOUT_MS = 25000;
const MAX_GET_RETRIES = 2;

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function friendlyErrorMessage(status: number, rawMessage?: string): string {
  if (rawMessage && rawMessage.length < 180 && !rawMessage.includes("Traceback") && !rawMessage.includes("sqlalchemy")) {
    return rawMessage;
  }
  if (status === 408 || status === 504) {
    return "The engine took too long to respond. Please try again in a moment.";
  }
  if (status === 502 || status === 503) {
    return "The engine is waking up or temporarily unavailable. Please retry in a few seconds.";
  }
  if (status === 429) {
    return "Too many requests right now. Please wait a moment and try again.";
  }
  return "Something went wrong while contacting DubLoop. Please try again.";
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

  const maxAttempts = method === "GET" ? MAX_GET_RETRIES + 1 : 1;
  let lastError: unknown = null;

  for (let attempt = 1; attempt <= maxAttempts; attempt++) {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
    try {
      const response = await fetch(url, {
        ...options,
        method,
        headers,
        credentials: "include",
        cache: "no-store",
        signal: options.signal ?? controller.signal,
      });

      if (!response.ok) {
        if (method === "GET" && [502, 503, 504].includes(response.status) && attempt < maxAttempts) {
          await sleep(700 * attempt);
          continue;
        }
        let message: string | undefined;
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
        throw new ApiError(friendlyErrorMessage(response.status, message), response.status, code, details);
      }

      if (response.status === 204) return undefined as T;
      return (await response.json()) as T;
    } catch (err) {
      if (err instanceof ApiError) throw err;
      lastError = err;
      const isAbort = err instanceof DOMException && err.name === "AbortError";
      if (method === "GET" && attempt < maxAttempts) {
        await sleep(700 * attempt);
        continue;
      }
      if (isAbort) {
        throw new ApiError(
          "Getting your games ready took longer than expected. The engine may still be waking up — please retry.",
          504,
          "request_timeout",
        );
      }
      throw new ApiError(
        "Unable to reach the DubLoop engine right now. Please check your connection and try again.",
        503,
        "network_error",
      );
    } finally {
      clearTimeout(timeoutId);
    }
  }

  throw lastError instanceof Error
    ? new ApiError(friendlyErrorMessage(503), 503, "network_error")
    : new ApiError("Unable to reach DubLoop.", 503, "network_error");
}

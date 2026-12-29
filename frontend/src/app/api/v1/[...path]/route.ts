import { NextRequest, NextResponse } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const FORWARD_HEADERS = [
  "accept",
  "authorization",
  "content-type",
  "cookie",
  "idempotency-key",
  "x-correlation-id",
  "x-csrf-token",
  "x-guest-token",
  "x-request-id",
];

function getBackendBase(): string {
  const configured =
    process.env.BACKEND_API_URL ||
    process.env.INTERNAL_API_URL ||
    "http://127.0.0.1:8000/api/v1";
  const trimmed = configured.trim().replace(/\/+$/, "");
  // Accept either origin-only (https://api.example.com) or versioned base (https://api.example.com/api/v1).
  if (trimmed.startsWith("/") || trimmed.endsWith("/api/v1")) {
    return trimmed;
  }
  return `${trimmed}/api/v1`;
}

async function proxyRequest(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> },
): Promise<NextResponse> {
  const { path } = await context.params;
  const subPath = path.join("/");
  const base = getBackendBase();

  // Safety guard against misconfigured recursive proxy loops
  if (base.startsWith("/") || base === `${req.nextUrl.origin}/api/v1`) {
    return NextResponse.json(
      { error: { code: "proxy_misconfigured", message: "BACKEND_API_URL must target the FastAPI origin." } },
      { status: 500 },
    );
  }

  const targetUrl = `${base}/${subPath}${req.nextUrl.search}`;
  const outHeaders = new Headers();
  for (const name of FORWARD_HEADERS) {
    const val = req.headers.get(name);
    if (val) outHeaders.set(name, val);
  }

  const hasBody = !["GET", "HEAD"].includes(req.method.toUpperCase());
  const body = hasBody ? await req.arrayBuffer() : undefined;

  try {
    const upstream = await fetch(targetUrl, {
      method: req.method,
      headers: outHeaders,
      body,
      redirect: "manual",
      cache: "no-store",
    });

    const respHeaders = new Headers();
    const contentType = upstream.headers.get("content-type");
    if (contentType) respHeaders.set("content-type", contentType);
    const reqId = upstream.headers.get("x-request-id");
    if (reqId) respHeaders.set("x-request-id", reqId);
    respHeaders.set("cache-control", "no-store");

    // Preserve multiple Set-Cookie headers cleanly for same-origin HTTP-only auth + CSRF cookies.
    const setCookies =
      typeof upstream.headers.getSetCookie === "function"
        ? upstream.headers.getSetCookie()
        : [];
    for (const cookie of setCookies) {
      respHeaders.append("set-cookie", cookie);
    }

    const payload = upstream.status === 204 ? null : await upstream.arrayBuffer();
    return new NextResponse(payload, { status: upstream.status, headers: respHeaders });
  } catch (err) {
    return NextResponse.json(
      {
        error: {
          code: "upstream_unreachable",
          message: `Backend API unreachable via proxy (${err instanceof Error ? err.message : "network error"}).`,
        },
      },
      { status: 502 },
    );
  }
}

export const GET = proxyRequest;
export const POST = proxyRequest;
export const PUT = proxyRequest;
export const PATCH = proxyRequest;
export const DELETE = proxyRequest;
export const OPTIONS = proxyRequest;

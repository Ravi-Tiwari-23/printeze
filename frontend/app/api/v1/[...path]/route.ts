import { NextRequest } from "next/server";
import { API_UPSTREAM_URL } from "@/lib/api-config";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

type Context = { params: Promise<{ path: string[] }> };
const hopHeaders = ["host", "connection", "content-length", "content-encoding", "transfer-encoding"];

async function proxy(request: NextRequest, context: Context) {
  const { path } = await context.params;
  const incoming = new URL(request.url);
  const suffix = incoming.pathname.endsWith("/") ? "/" : "";
  const target = `${API_UPSTREAM_URL}/${path.map(encodeURIComponent).join("/")}${suffix}${incoming.search}`;
  const headers = new Headers(request.headers);
  for (const name of hopHeaders) headers.delete(name);
  try {
    const upstream = await fetch(target, {
      method: request.method,
      headers,
      body: request.method === "GET" || request.method === "HEAD" ? undefined : await request.arrayBuffer(),
      redirect: "manual",
      cache: "no-store",
    });
    const responseHeaders = new Headers(upstream.headers);
    for (const name of hopHeaders) responseHeaders.delete(name);
    const location = responseHeaders.get("location");
    if (location) {
      const resolved = new URL(location, target);
      if (resolved.origin === new URL(API_UPSTREAM_URL).origin) {
        responseHeaders.set("location", `${incoming.origin}${resolved.pathname}${resolved.search}`);
      }
    }
    return new Response(upstream.body, { status: upstream.status, headers: responseHeaders });
  } catch {
    return Response.json({ error: { message: "The service is temporarily unavailable." } }, { status: 503 });
  }
}

export { proxy as GET, proxy as HEAD, proxy as POST, proxy as PUT, proxy as PATCH, proxy as DELETE, proxy as OPTIONS };

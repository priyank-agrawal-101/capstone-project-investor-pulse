import { NextRequest, NextResponse } from "next/server";
import { identity } from "@/lib/session";
export const dynamic = "force-dynamic";

async function proxy(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  try {
    const { path } = await context.params;
    if (!path.length || path.some(segment => !/^[a-zA-Z0-9_-]{1,120}$/.test(segment))) return NextResponse.json({ message: "Route not found." }, { status: 404 });
    if (path[0] === "questions" && path.length === 3 && path[2] === "handoff") return NextResponse.json({ message: "Route not found." }, { status: 404 });
    const user = await identity(path[0] === "questions" && request.method === "POST");
    const internal = path[0] === "internal";
    if (internal && !user.reviewer) return NextResponse.json({ message: "Reviewer login required." }, { status: 401 });
    if (!internal && !["questions", "funds", "knowledge", "explainers", "sources", "resources", "pulses"].includes(path[0])) return NextResponse.json({ message: "Route not found." }, { status: 404 });
    const write = !["GET", "HEAD"].includes(request.method);
    if (write && request.headers.get("origin") !== request.nextUrl.origin) return NextResponse.json({ message: "Origin check failed." }, { status: 403 });
    const token = process.env.INVESTORPULSE_PROXY_TOKEN;
    if (!token) return NextResponse.json({ message: "The backend connection needs configuration." }, { status: 503 });
    let body: Uint8Array | undefined;
    if (write) {
      const reader = request.body?.getReader();
      const chunks: Uint8Array[] = [];
      let length = 0;
      if (reader) {
        while (true) {
          const chunk = await reader.read();
          if (chunk.done) break;
          length += chunk.value.length;
          if (length > 1_100_000) { await reader.cancel(); return NextResponse.json({ message: "Request too large." }, { status: 413 }); }
          chunks.push(chunk.value);
        }
      }
      body = Buffer.concat(chunks);
    }
    const base = process.env.INVESTORPULSE_BACKEND_URL || "http://127.0.0.1:8020";
    const upstream = await fetch(base + "/" + path.join("/") + request.nextUrl.search, {
      method: request.method, body: body as BodyInit | undefined, cache: "no-store",
      headers: { Authorization: "Bearer " + token, "X-Owner": user.owner, "X-Role": user.reviewer ? "reviewer" : "public", "Content-Type": "application/json" },
      signal: AbortSignal.timeout(10000)
    });
    return new NextResponse(await upstream.text(), { status: upstream.status, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });
  } catch { return NextResponse.json({ message: "Connection unavailable. Your saved question will remain available." }, { status: 503 }); }
}
export const GET = proxy;
export const POST = proxy;
export const PATCH = proxy;

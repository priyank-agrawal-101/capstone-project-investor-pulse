import { createHash, timingSafeEqual } from "node:crypto";
import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";
import { cookieOptions, identity, sign } from "@/lib/session";

const attempts = new Map<string, number[]>();
function same(a: string, b: string) { return timingSafeEqual(createHash("sha256").update(a).digest(), createHash("sha256").update(b).digest()); }
export async function GET() {
  try { return NextResponse.json({ reviewer: (await identity()).reviewer }); }
  catch { return NextResponse.json({ message: "Session service unavailable." }, { status: 503 }); }
}
export async function POST(request: NextRequest) {
  if (request.headers.get("origin") !== request.nextUrl.origin) return NextResponse.json({ message: "Origin check failed." }, { status: 403 });
  const key = createHash("sha256").update(request.headers.get("x-forwarded-for") || "local").digest("hex");
  const recent = (attempts.get(key) || []).filter(time => time > Date.now() - 300000);
  if (recent.length >= 10) return NextResponse.json({ message: "Too many login attempts. Try again later." }, { status: 429 });
  attempts.set(key, [...recent, Date.now()]);
  if (attempts.size > 1000) attempts.clear();
  try {
    if (Number(request.headers.get("content-length") || "0") > 4096) return NextResponse.json({ message: "Invalid login." }, { status: 413 });
    const input: unknown = await request.json();
    if (typeof input !== "object" || !input || !("username" in input) || !("password" in input)) throw new Error();
    const username = process.env.INVESTORPULSE_REVIEWER_USERNAME;
    const password = process.env.INVESTORPULSE_REVIEWER_PASSWORD;
    if (!username || !password) return NextResponse.json({ message: "Reviewer login needs server configuration." }, { status: 503 });
    if (typeof input.username !== "string" || typeof input.password !== "string" || !same(input.username, username) || !same(input.password, password))
      return NextResponse.json({ message: "Check the shared reviewer credentials." }, { status: 401 });
    (await cookies()).set("cl_reviewer", sign("shared-reviewer", 14400), { ...cookieOptions, maxAge: 14400 });
    return NextResponse.json({ reviewer: true });
  } catch { return NextResponse.json({ message: "Check the login fields." }, { status: 422 }); }
}
export async function DELETE(request: NextRequest) {
  if (request.headers.get("origin") !== request.nextUrl.origin) return NextResponse.json({ message: "Origin check failed." }, { status: 403 });
  (await cookies()).delete("cl_reviewer");
  return NextResponse.json({ reviewer: false });
}

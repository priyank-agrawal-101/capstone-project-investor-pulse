import { randomUUID } from "node:crypto";
import { NextRequest, NextResponse } from "next/server";
import { cookieOptions, sign, verify } from "@/lib/session-token";

export function proxy(request: NextRequest) {
  if (verify(request.cookies.get("cl_session")?.value)) return NextResponse.next();
  const value = sign(randomUUID(), 604800);
  request.cookies.set("cl_session", value);
  const response = NextResponse.next({ request: { headers: request.headers } });
  response.cookies.set("cl_session", value, { ...cookieOptions, maxAge: 604800 });
  return response;
}

export const config = {
  matcher: ["/((?!api/|_next/|favicon.ico|robots.txt|sitemap.xml).*)"],
};

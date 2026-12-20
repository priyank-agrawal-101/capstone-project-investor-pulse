import { createHmac, randomUUID, timingSafeEqual } from "node:crypto";
import { cookies } from "next/headers";

function secret() {
  const key = process.env.INVESTORPULSE_SESSION_SECRET;
  if (!key || key.length < 32) throw new Error("Session configuration unavailable");
  return key;
}
function signature(value: string) { return createHmac("sha256", secret()).update(value).digest("base64url"); }
export function sign(id: string, seconds: number) {
  const payload = Buffer.from(JSON.stringify({ id, expires: Date.now() + seconds * 1000 })).toString("base64url");
  return payload + "." + signature(payload);
}
function verify(value: string | undefined): string | null {
  if (!value) return null;
  try {
    const [payload, mac] = value.split(".");
    const expected = signature(payload);
    if (mac.length !== expected.length || !timingSafeEqual(Buffer.from(mac), Buffer.from(expected))) return null;
    const data: unknown = JSON.parse(Buffer.from(payload, "base64url").toString());
    if (typeof data !== "object" || !data || !("id" in data) || !("expires" in data)) return null;
    return typeof data.id === "string" && typeof data.expires === "number" && data.expires > Date.now() ? data.id : null;
  } catch { return null; }
}
export const cookieOptions = { httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "lax" as const, path: "/" };
export async function identity() {
  const jar = await cookies();
  let owner = verify(jar.get("cl_session")?.value);
  if (!owner) {
    owner = randomUUID();
    jar.set("cl_session", sign(owner, 604800), { ...cookieOptions, maxAge: 604800 });
  }
  return { owner, reviewer: verify(jar.get("cl_reviewer")?.value) === "shared-reviewer" };
}

import { randomUUID } from "node:crypto";
import { cookies } from "next/headers";
import { cookieOptions, sign, verify } from "./session-token";
export { cookieOptions, sign } from "./session-token";

export async function identity(persist = false) {
  const jar = await cookies();
  let owner = verify(jar.get("cl_session")?.value);
  if (!owner) {
    owner = randomUUID();
    if (persist) jar.set("cl_session", sign(owner, 604800), { ...cookieOptions, maxAge: 604800 });
  }
  return { owner, reviewer: verify(jar.get("cl_reviewer")?.value) === "shared-reviewer" };
}

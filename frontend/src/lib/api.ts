"use client";
import { useCallback, useEffect, useState } from "react";
import type { components } from "@/contracts/api";
export type Question = components["schemas"]["Question"];
export type Knowledge = components["schemas"]["Knowledge"];
export type Source = components["schemas"]["Source"];
export type PublicPulse = components["schemas"]["PublicPulse"];
export type Pulse = components["schemas"]["Pulse"];
export type Dashboard = components["schemas"]["Dashboard"];
export type Resources = components["schemas"]["PublicResources"];

export class ApiError extends Error {
  constructor(message: string, readonly status: number) { super(message); }
}

export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const response = await fetch("/api/" + path, { method, cache: "no-store", headers: { "Content-Type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) });
  let data: unknown;
  try { data = await response.json(); }
  catch { throw new Error("The service is unavailable. Try reading your saved question again."); }
  if (!response.ok) throw new ApiError(typeof data === "object" && data && "message" in data && typeof data.message === "string" ? data.message : "Request unavailable.", response.status);
  return data as T;
}
export function useData<T>(path: string, initial: T) {
  const [data, setData] = useState(initial);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const refresh = useCallback(async () => {
    try { setData(await api<T>(path)); setError(""); }
    catch (error) { setError(error instanceof Error ? error.message : "Connection unavailable."); }
    finally { setLoading(false); }
  }, [path]);
  useEffect(() => { void refresh(); }, [refresh]);
  return { data, error, loading, refresh };
}
export const featured = [
  "What is the expense ratio for HDFC Flexi Cap Direct Growth?",
  "How does exit load work?",
  "How do I change an SIP date?",
  "What are the KYC steps?"
];

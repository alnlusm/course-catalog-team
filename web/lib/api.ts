import type { ActionResult, Problem } from "@/lib/types";

export const API_URL = process.env.API_URL;
if (!API_URL) throw new Error("API_URL is not set: create .env.local");

export class ApiUnavailable extends Error {}

export async function apiFetch(path: string, init: RequestInit = {}, token?: string) {
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (init.body && typeof init.body === "string") headers.set("Content-Type", "application/json");
  try {
    return await fetch(`${API_URL}${path}`, { ...init, headers, cache: "no-store" });
  } catch {
    throw new ApiUnavailable("The server is not available. Try again in a minute.");
  }
}

export async function getJson<T>(path: string, token?: string): Promise<T> {
  const res = await apiFetch(path, {}, token);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export async function problemResult(res: Response, fallback: string): Promise<ActionResult> {
  const problem: Problem = await res.json().catch(() => ({}));
  const fields: Record<string, string> = {};
  for (const error of problem.errors ?? []) fields[error.field] = error.message;
  return { ok: false, message: problem.detail ?? fallback, fields };
}

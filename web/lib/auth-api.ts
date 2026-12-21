import "server-only";
import { apiFetch } from "@/lib/api";
import { readToken } from "@/lib/session";

export async function authFetch(path: string, init: RequestInit = {}) {
  const token = await readToken();
  if (!token) return null;
  return apiFetch(path, init, token);
}

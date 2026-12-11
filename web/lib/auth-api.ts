import "server-only";
import { API_URL } from "@/lib/api";
import { readToken } from "@/lib/session";

export async function authFetch(path: string, init: RequestInit = {}) {
  const token = await readToken();
  if (!token) return null;
  return fetch(`${API_URL}${path}`, {
    ...init,
    headers: {
      ...init.headers,
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    },
    cache: "no-store",
  });
}

import "server-only";
import { cache } from "react";
import { redirect } from "next/navigation";
import { apiFetch } from "@/lib/api";
import { readToken } from "@/lib/session";

export type CurrentUser = {
  id: number;
  email: string;
  role: string;
  studentId: number | null;
};

export const getUser = cache(async (): Promise<CurrentUser | null> => {
  const token = await readToken();
  if (!token) return null;
  const res = await apiFetch("/me", {}, token);
  if (res.status === 401) return null;
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
});

export async function verifySession(next = "/account"): Promise<CurrentUser> {
  const user = await getUser();
  if (user === null) {
    const expired = (await readToken()) ? "&expired=1" : "";
    redirect(`/login?next=${encodeURIComponent(next)}${expired}`);
  }
  return user;
}

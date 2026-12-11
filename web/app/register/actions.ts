"use server";

import { redirect } from "next/navigation";
import { API_URL } from "@/lib/api";
import { saveToken } from "@/lib/session";

export type RegisterState =
  | { errors?: Record<string, string>; error?: string; email?: string; name?: string }
  | undefined;

export async function register(
  _prev: RegisterState,
  formData: FormData,
): Promise<RegisterState> {
  const email = String(formData.get("email"));
  const name = String(formData.get("name"));
  const res = await fetch(`${API_URL}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, name, password: String(formData.get("password")) }),
    cache: "no-store",
  });
  if (res.status === 201) {
    const { access_token } = await res.json();
    await saveToken(access_token, 15 * 60);
    redirect("/my-courses");
  }
  const problem = await res.json().catch(() => ({}));
  if (res.status === 422 && Array.isArray(problem.errors)) {
    const errors: Record<string, string> = {};
    for (const item of problem.errors) errors[item.field] = item.message;
    return { errors, email, name };
  }
  return { error: problem.detail ?? "Registration failed", email, name };
}

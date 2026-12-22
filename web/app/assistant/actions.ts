"use server";

import { problemResult } from "@/lib/api";
import { authFetch } from "@/lib/auth-api";

export type Found = { courseId: string; title: string; score: number };
export type Recommendation = { courseId: string; reason: string };

type Answer<T> = { ok: true; data: T } | { ok: false; message: string };

async function call<T>(path: string, init: RequestInit, fallback: string): Promise<Answer<T>> {
  const res = await authFetch(path, init);
  if (res === null || res.status === 401) return { ok: false, message: "Sign in again to use the assistant" };
  if (res.status === 429) return { ok: false, message: "Too many requests. Wait a minute and try again" };
  if (!res.ok) return { ok: false, message: (await problemResult(res, fallback)).message ?? fallback };
  return { ok: true, data: await res.json() };
}

export async function recommend(interests: string) {
  return call<{ recommendations: Recommendation[]; mode: string; model: string }>(
    "/ai/recommend",
    { method: "POST", body: JSON.stringify({ interests }) },
    "Could not get recommendations",
  );
}

export async function ask(question: string) {
  return call<{ answer: string; sources: Found[] }>(
    "/ai/ask",
    { method: "POST", body: JSON.stringify({ question }) },
    "Could not get an answer",
  );
}

export async function search(q: string) {
  return call<Found[]>(`/search?${new URLSearchParams({ q, limit: "5" })}`, {}, "Search failed");
}

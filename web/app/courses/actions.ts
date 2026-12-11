"use server";

import { redirect } from "next/navigation";
import { authFetch } from "@/lib/auth-api";
import { verifySession } from "@/lib/dal";

export type ActionResult = { ok: boolean; likes?: number; message?: string };

export async function likeCourse(courseId: string): Promise<ActionResult> {
  const res = await authFetch(`/courses/${courseId}/like`, { method: "POST" });
  if (res === null || res.status === 401) {
    redirect(`/login?next=/courses/${courseId}`);
  }
  if (!res.ok) return { ok: false, message: "Failed to like the course" };
  const course = await res.json();
  return { ok: true, likes: course.likes };
}

export async function enrollInCourse(courseId: string): Promise<ActionResult> {
  const user = await verifySession(`/courses/${courseId}`);
  if (user.studentId === null) {
    return { ok: false, message: "Only students can enroll" };
  }
  const res = await authFetch("/enrollments", {
    method: "POST",
    body: JSON.stringify({ courseId, studentId: user.studentId }),
  });
  if (res === null) redirect(`/login?next=/courses/${courseId}`);
  if (res.status === 201) return { ok: true, message: "You are enrolled" };
  const problem = await res.json().catch(() => ({}));
  return { ok: false, message: problem.detail ?? "Could not enroll" };
}

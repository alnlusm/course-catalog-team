"use server";

import { redirect } from "next/navigation";
import { apiFetch, problemResult } from "@/lib/api";
import { authFetch } from "@/lib/auth-api";
import { getUser } from "@/lib/dal";
import type { ActionResult, Course, Progress } from "@/lib/types";

function toLogin(path: string): never {
  redirect(`/login?next=${encodeURIComponent(path)}`);
}

export async function likeCourse(courseId: string): Promise<ActionResult & { likes?: number }> {
  const res = await authFetch(`/courses/${courseId}/like`, { method: "POST" });
  if (res === null || res.status === 401) toLogin(`/courses/${courseId}`);
  if (!res.ok) return problemResult(res, "Could not like the course");
  const course: Course = await res.json();
  return { ok: true, likes: course.likes };
}

export async function enrollInCourse(
  courseId: string,
  back = `/courses/${courseId}`,
): Promise<ActionResult & { enrollmentId?: number }> {
  const user = await getUser();
  if (user === null) toLogin(back);
  if (user.studentId === null) return { ok: false, message: "Only students can enroll" };
  const res = await authFetch("/enrollments", {
    method: "POST",
    body: JSON.stringify({ courseId, studentId: user.studentId }),
  });
  if (res === null || res.status === 401) toLogin(back);
  if (res.status !== 201) return problemResult(res, "Could not enroll");
  const enrollment: { id: number } = await res.json();
  return { ok: true, enrollmentId: enrollment.id, message: "You are enrolled" };
}

export async function cancelEnrollment(enrollmentId: number): Promise<ActionResult> {
  const res = await authFetch(`/enrollments/${enrollmentId}`, { method: "DELETE" });
  if (res === null || res.status === 401) toLogin("/my-courses");
  if (res.status !== 204) return problemResult(res, "Could not cancel the enrollment");
  return { ok: true, message: "Enrollment cancelled" };
}

export async function setFavorite(courseId: string, favorite: boolean): Promise<ActionResult> {
  const res = await authFetch(`/favorites/${courseId}`, { method: favorite ? "PUT" : "DELETE" });
  if (res === null || res.status === 401) toLogin(`/courses/${courseId}`);
  if (res.status !== 204) return problemResult(res, "Could not update favorites");
  return { ok: true };
}

export async function getTicket(): Promise<string | null> {
  const res = await authFetch("/ws/ticket", { method: "POST" });
  if (res === null || !res.ok) return null;
  const body: { ticket: string } = await res.json();
  return body.ticket;
}

export async function readCounters(courseId: string): Promise<{ likes: number; enrolled: number } | null> {
  const res = await apiFetch(`/courses/${courseId}`);
  if (!res.ok) return null;
  const course: Course = await res.json();
  return { likes: course.likes, enrolled: course.enrolledCount };
}

export async function setCompleted(lessonId: number, completed: boolean): Promise<ActionResult & { progress?: Progress }> {
  const res = await authFetch(`/lessons/${lessonId}/progress`, {
    method: "PUT",
    body: JSON.stringify({ completed }),
  });
  if (res === null || res.status === 401) toLogin("/my-courses");
  if (!res.ok) return problemResult(res, "Could not save the mark");
  return { ok: true, progress: await res.json() };
}

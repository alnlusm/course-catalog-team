"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { problemResult } from "@/lib/api";
import { authFetch } from "@/lib/auth-api";
import type { ActionResult, Lesson } from "@/lib/types";

async function send(path: string, method: string, body?: unknown) {
  const res = await authFetch(path, { method, body: body === undefined ? undefined : JSON.stringify(body) });
  if (res === null || res.status === 401) redirect("/login?next=/admin/courses&expired=1");
  return res;
}

export async function saveCourse(_prev: ActionResult | undefined, form: FormData): Promise<ActionResult> {
  const editing = form.get("mode") === "edit";
  const id = String(form.get("id") ?? "").trim();
  const body = {
    title: String(form.get("title") ?? "").trim(),
    description: String(form.get("description") ?? "").trim(),
    credits: Number(form.get("credits")),
    isElective: form.get("isElective") === "on",
    level: String(form.get("level")),
  };
  const res = editing
    ? await send(`/courses/${encodeURIComponent(id)}`, "PUT", body)
    : await send("/courses", "POST", { id, ...body });
  if (!res.ok) return problemResult(res, "Could not save the course");

  const tags = String(form.get("tags") ?? "")
    .split(",")
    .map((tag) => tag.trim().toLowerCase())
    .filter(Boolean);
  const tagRes = await send(`/courses/${encodeURIComponent(id)}/tags`, "PUT", { tags });
  if (!tagRes.ok) {
    const result = await problemResult(tagRes, "The course is saved, but the tags are not");
    return { ...result, fields: { tags: Object.values(result.fields ?? {})[0] ?? "Use lower-case words and hyphens" } };
  }
  revalidatePath("/admin/courses");
  return { ok: true, message: editing ? "Course updated" : "Course created" };
}

export async function deleteCourse(id: string): Promise<ActionResult> {
  const res = await send(`/courses/${encodeURIComponent(id)}`, "DELETE");
  if (res.status !== 204) return problemResult(res, "Could not delete the course");
  revalidatePath("/admin/courses");
  return { ok: true, message: "Course deleted" };
}

export async function saveLesson(
  courseId: string,
  lessonId: number | null,
  values: { title: string; description: string; durationSeconds: number; position: number | null; isPreview: boolean },
): Promise<ActionResult & { lesson?: Lesson }> {
  const res = lessonId === null
    ? await send(`/courses/${encodeURIComponent(courseId)}/lessons`, "POST", values)
    : await send(`/lessons/${lessonId}`, "PUT", values);
  if (!res.ok) return problemResult(res, "Could not save the lesson");
  return { ok: true, lesson: await res.json() };
}

export async function deleteLesson(lessonId: number): Promise<ActionResult> {
  const res = await send(`/lessons/${lessonId}`, "DELETE");
  if (res.status !== 204) return problemResult(res, "Could not delete the lesson");
  return { ok: true };
}

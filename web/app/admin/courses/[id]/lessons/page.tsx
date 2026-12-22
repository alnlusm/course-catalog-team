import Link from "next/link";
import { notFound } from "next/navigation";
import LessonAdmin from "@/components/LessonAdmin";
import { apiFetch } from "@/lib/api";
import { readToken } from "@/lib/session";
import type { Course, Lesson } from "@/lib/types";

export default async function AdminLessonsPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const token = await readToken();
  const courseRes = await apiFetch(`/courses/${encodeURIComponent(id)}`);
  if (courseRes.status === 404) notFound();
  if (!courseRes.ok) throw new Error(`API error: ${courseRes.status}`);
  const course: Course = await courseRes.json();
  const res = await apiFetch(`/courses/${encodeURIComponent(id)}/lessons`, {}, token);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  const lessons: Lesson[] = await res.json();

  return (
    <section>
      <Link href="/admin/courses" className="text-sm text-ink-soft hover:text-rosewood">
        ← All courses
      </Link>
      <h1 className="mt-4 font-serif text-3xl text-ink">Lessons: {course.title}</h1>
      <LessonAdmin courseId={course.id} lessons={lessons} maxMb={Number(process.env.MAX_VIDEO_MB ?? 50)} />
    </section>
  );
}

import Link from "next/link";
import { notFound } from "next/navigation";
import CompletedToggle from "@/components/CompletedToggle";
import EnrollButton from "@/components/EnrollButton";
import LessonPlayer from "@/components/LessonPlayer";
import { apiFetch, getJson } from "@/lib/api";
import { verifySession } from "@/lib/dal";
import { duration } from "@/lib/format";
import { readToken } from "@/lib/session";
import type { Lesson, LessonDetail, Progress } from "@/lib/types";

type Props = { params: Promise<{ id: string; lessonId: string }> };

export default async function LessonPage({ params }: Props) {
  const { id, lessonId } = await params;
  if (!/^\d+$/.test(lessonId)) notFound();
  const path = `/courses/${id}/lessons/${lessonId}`;
  const user = await verifySession(path);
  const token = await readToken();
  const res = await apiFetch(`/lessons/${lessonId}`, {}, token);

  if (res.status === 403) {
    return (
      <section className="max-w-xl">
        <Link href={`/courses/${id}`} className="text-sm text-ink-soft hover:text-rosewood">
          ← Back to the course
        </Link>
        <h1 className="mt-4 font-serif text-3xl text-ink">Enrollment required</h1>
        <p className="mt-2 text-ink-soft">This lesson is open to students of the course. Enroll to watch it.</p>
        {user.studentId !== null && <EnrollButton courseId={id} back={path} />}
      </section>
    );
  }
  if (res.status === 404) notFound();
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  const lesson: LessonDetail = await res.json();
  if (lesson.courseId !== id) notFound();

  const lessons = await getJson<Lesson[]>(`/courses/${id}/lessons`, user.role === "admin" ? token : undefined);
  const visible = lessons.filter((item) => user.role === "admin" || item.hasVideo !== false);
  const index = visible.findIndex((item) => item.id === lesson.id);
  const previous = visible[index - 1];
  const next = visible[index + 1];
  let progress: Progress | null = null;
  let enrolled = false;
  if (user.studentId !== null) {
    const [prog, enrollments] = await Promise.all([
      getJson<Progress>(`/courses/${id}/progress`, token),
      getJson<{ courseId: string }[]>(`/students/${user.studentId}/enrollments`, token),
    ]);
    progress = prog;
    enrolled = enrollments.some((e) => e.courseId === id);
  }

  return (
    <article className="max-w-3xl">
      <Link href={`/courses/${id}`} className="text-sm text-ink-soft hover:text-rosewood">
        ← Back to the course
      </Link>
      <h1 className="mt-4 font-serif text-3xl text-ink">
        {lesson.position}. {lesson.title}
      </h1>
      <p className="mt-1 text-sm text-ink-soft">{duration(lesson.durationSeconds)}</p>
      <div className="mt-6">
        {lesson.hasVideo ? <LessonPlayer lessonId={lesson.id} /> : <p className="text-ink-soft">This lesson has no video yet.</p>}
      </div>
      <p className="mt-6 whitespace-pre-line leading-relaxed text-ink-soft">{lesson.description}</p>
      {enrolled && (
        <div className="mt-6">
          <CompletedToggle lessonId={lesson.id} initial={progress?.completedLessonIds.includes(lesson.id) ?? false} />
        </div>
      )}
      <nav aria-label="Lessons" className="mt-8 flex justify-between gap-4 border-t border-blush-200 pt-4 text-sm">
        {previous ? (
          <Link href={`/courses/${id}/lessons/${previous.id}`} className="text-rosewood underline">
            ← {previous.title}
          </Link>
        ) : (
          <span />
        )}
        {next && (
          <Link href={`/courses/${id}/lessons/${next.id}`} className="text-rosewood underline">
            {next.title} →
          </Link>
        )}
      </nav>
    </article>
  );
}

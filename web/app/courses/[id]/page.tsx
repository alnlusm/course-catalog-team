import Link from "next/link";
import { notFound } from "next/navigation";
import { CheckCircle2, Lock, PlayCircle } from "lucide-react";
import CourseLive from "@/components/CourseLive";
import { apiFetch, getJson } from "@/lib/api";
import { getUser } from "@/lib/dal";
import { duration } from "@/lib/format";
import { readToken } from "@/lib/session";
import type { Course, Lesson, Progress } from "@/lib/types";

type Similar = { courseId: string; title: string; score: number };
type EnrollmentRow = { id: number; courseId: string };

export default async function CoursePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const res = await apiFetch(`/courses/${encodeURIComponent(id)}`);
  if (res.status === 404) notFound();
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  const course: Course = await res.json();

  const user = await getUser();
  const token = await readToken();
  const [lessons, similar] = await Promise.all([
    getJson<Lesson[]>(`/courses/${id}/lessons`),
    getJson<Similar[]>(`/courses/${id}/similar?limit=4`),
  ]);

  let progress: Progress | null = null;
  let enrollmentId: number | null = null;
  let favorite = false;
  if (user?.studentId != null) {
    const [prog, enrollments, favorites] = await Promise.all([
      getJson<Progress>(`/courses/${id}/progress`, token),
      getJson<EnrollmentRow[]>(`/students/${user.studentId}/enrollments`, token),
      getJson<Course[]>("/favorites", token),
    ]);
    progress = prog;
    enrollmentId = enrollments.find((e) => e.courseId === id)?.id ?? null;
    favorite = favorites.some((c) => c.id === id);
  }
  const enrolled = enrollmentId !== null;
  const done = new Set(progress?.completedLessonIds ?? []);
  const nextLesson = progress?.nextLessonId ?? lessons[0]?.id;
  const canOpen = (lesson: Lesson) => enrolled || lesson.isPreview || user?.role === "admin";

  return (
    <article className="max-w-3xl">
      <Link href="/courses" className="text-sm text-ink-soft hover:text-rosewood">
        ← All courses
      </Link>
      <h1 className="mt-4 font-serif text-3xl text-ink">{course.title}</h1>
      <p className="mt-4 leading-relaxed text-ink-soft">{course.description}</p>
      <div className="mt-6 flex flex-wrap items-center gap-2 text-sm">
        <span className="rounded-md bg-blush-100 px-3 py-1 text-rosewood">{course.credits} credits</span>
        <span className="rounded-md bg-blush-100 px-3 py-1 text-rosewood">{course.level}</span>
        {course.isElective && <span className="rounded-md border border-blush-300 px-3 py-1 text-ink-soft">Elective</span>}
        {course.tags.map((tag) => (
          <Link key={tag} href={`/courses?tag=${tag}`} className="rounded-md border border-blush-200 px-3 py-1 text-ink-soft hover:bg-blush-100">
            #{tag}
          </Link>
        ))}
      </div>
      <div className="mt-6">
        <CourseLive
          courseId={course.id}
          likes={course.likes}
          enrolled={course.enrolledCount}
          signedIn={user !== null}
          isStudent={user?.studentId != null}
          enrollmentId={enrollmentId}
          favorite={favorite}
        />
      </div>

      <section className="mt-10 border-t border-blush-200 pt-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="font-serif text-xl text-ink">
            Lessons <span className="text-base text-ink-soft">· {lessons.length} · {duration(course.durationSeconds)}</span>
          </h2>
          {enrolled && nextLesson && (
            <Link
              href={`/courses/${id}/lessons/${nextLesson}`}
              className="rounded-lg bg-rosewood px-4 py-2 text-sm text-white hover:bg-rosewood/90"
            >
              {progress && progress.completedLessons > 0 ? "Continue" : "Start"}
            </Link>
          )}
        </div>
        {progress && enrolled && (
          <div className="mt-4">
            <div className="h-2 rounded-full bg-blush-100" role="progressbar" aria-valuenow={progress.percent} aria-valuemin={0} aria-valuemax={100} aria-label="Course progress">
              <div className="h-2 rounded-full bg-rosewood" style={{ width: `${progress.percent}%` }} />
            </div>
            <p className="mt-1 text-sm text-ink-soft">
              {progress.completedLessons} of {progress.totalLessons} lessons completed · {progress.percent}%
            </p>
          </div>
        )}
        {lessons.length === 0 ? (
          <p className="mt-4 text-ink-soft">Lessons will appear here soon.</p>
        ) : (
          <ol className="mt-4 divide-y divide-blush-200 rounded-lg border border-blush-200 bg-white">
            {lessons.map((lesson) => {
              const Icon = done.has(lesson.id) ? CheckCircle2 : canOpen(lesson) ? PlayCircle : Lock;
              const label = done.has(lesson.id) ? "completed" : canOpen(lesson) ? "open" : "locked";
              const body = (
                <>
                  <Icon aria-label={label} className="size-4 shrink-0 text-rosewood" />
                  <span className="flex-1">
                    {lesson.position}. {lesson.title}
                    {lesson.isPreview && <span className="ml-2 rounded bg-blush-100 px-1.5 text-xs text-rosewood">preview</span>}
                  </span>
                  <span className="text-sm text-ink-soft">{duration(lesson.durationSeconds)}</span>
                </>
              );
              return (
                <li key={lesson.id}>
                  {canOpen(lesson) || user === null ? (
                    <Link href={`/courses/${id}/lessons/${lesson.id}`} className="flex items-center gap-3 px-4 py-3 text-ink hover:bg-blush-50">
                      {body}
                    </Link>
                  ) : (
                    <div className="flex items-center gap-3 px-4 py-3 text-ink-soft">{body}</div>
                  )}
                </li>
              );
            })}
          </ol>
        )}
      </section>

      {similar.length > 0 && (
        <section className="mt-10 border-t border-blush-200 pt-6">
          <h2 className="font-serif text-xl text-ink">Similar courses</h2>
          <ul className="mt-4 grid gap-2 sm:grid-cols-2">
            {similar.map((item) => (
              <li key={item.courseId}>
                <Link href={`/courses/${item.courseId}`} className="block rounded-lg border border-blush-200 bg-white px-4 py-3 text-ink hover:border-blush-400">
                  {item.title}
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
    </article>
  );
}

import Link from "next/link";
import CancelEnrollment from "@/components/CancelEnrollment";
import { verifySession } from "@/lib/dal";
import { gql } from "@/lib/graphql";
import { readToken } from "@/lib/session";

const MY_COURSES = `
  query MyCourses($id: ID!) {
    student(id: $id) {
      name
      enrollments {
        id
        enrolledAt
        course { id title level lessonsCount }
        progress { completedLessons totalLessons percent nextLessonId }
      }
    }
  }
`;

type MyCourses = {
  student: {
    name: string;
    enrollments: {
      id: string;
      enrolledAt: string;
      course: { id: string; title: string; level: string; lessonsCount: number };
      progress: { completedLessons: number; totalLessons: number; percent: number; nextLessonId: string | null };
    }[];
  } | null;
};

export default async function MyCoursesPage() {
  const user = await verifySession("/my-courses");
  if (user.studentId === null) {
    return <p className="text-ink-soft">Administrators have no enrollments.</p>;
  }
  const { student } = await gql<MyCourses>(MY_COURSES, { id: String(user.studentId) }, await readToken());
  if (student === null) throw new Error("Student not found");

  return (
    <section className="mx-auto max-w-3xl">
      <h1 className="font-serif text-3xl text-ink">My courses</h1>
      <p className="mt-2 text-sm text-ink-soft">{student.name}</p>
      {student.enrollments.length === 0 ? (
        <p className="mt-6 text-ink-soft">
          You are not enrolled in any course yet.{" "}
          <Link href="/courses" className="text-rosewood underline">
            Open the catalog
          </Link>
        </p>
      ) : (
        <ul className="mt-6 space-y-3">
          {student.enrollments.map(({ id, enrolledAt, course, progress }) => (
            <li key={id} className="rounded-lg border border-blush-200 bg-white p-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <Link href={`/courses/${course.id}`} className="font-medium text-ink hover:text-rosewood">
                    {course.title}
                  </Link>
                  <p className="text-sm text-ink-soft">
                    {course.level} · enrolled {new Date(enrolledAt).toLocaleDateString("en-GB")}
                  </p>
                </div>
                <CancelEnrollment enrollmentId={Number(id)} title={course.title} />
              </div>
              {progress.totalLessons > 0 && (
                <div className="mt-3 flex flex-wrap items-center gap-3">
                  <div className="h-2 min-w-40 flex-1 rounded-full bg-blush-100" role="progressbar" aria-valuenow={progress.percent} aria-valuemin={0} aria-valuemax={100} aria-label={`Progress in ${course.title}`}>
                    <div className="h-2 rounded-full bg-rosewood" style={{ width: `${progress.percent}%` }} />
                  </div>
                  <span className="text-sm text-ink-soft">
                    {progress.completedLessons}/{progress.totalLessons}
                  </span>
                  {progress.nextLessonId && (
                    <Link
                      href={`/courses/${course.id}/lessons/${progress.nextLessonId}`}
                      className="rounded-lg bg-rosewood px-3 py-1.5 text-sm text-white hover:bg-rosewood/90"
                    >
                      Continue
                    </Link>
                  )}
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

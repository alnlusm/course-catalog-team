import { getJson } from "@/lib/api";
import { authFetch } from "@/lib/auth-api";
import { verifySession } from "@/lib/dal";

type Student = { id: number; name: string; email: string };
type Enrollment = { id: number; courseId: string };
type Course = { id: string; title: string; credits: number; level: string };

export default async function MyCoursesRestPage() {
  const user = await verifySession("/my-courses-rest");
  if (user.studentId === null) {
    return <p className="text-ink-soft">Administrators have no enrollments.</p>;
  }
  const [studentRes, enrollmentsRes] = await Promise.all([
    authFetch(`/students/${user.studentId}`),
    authFetch(`/students/${user.studentId}/enrollments`),
  ]);
  if (!studentRes?.ok || !enrollmentsRes?.ok) throw new Error("API error");
  const student: Student = await studentRes.json();
  const enrollments: Enrollment[] = await enrollmentsRes.json();
  const courses = await Promise.all(
    enrollments.map((e) => getJson<Course>(`/courses/${e.courseId}`)),
  );

  return (
    <section className="mx-auto max-w-2xl">
      <h1 className="font-serif text-3xl text-ink">My courses: {student.name}</h1>
      <p className="mt-2 text-sm text-ink-soft">Loaded over REST</p>
      <ul className="mt-6 space-y-2">
        {courses.map((c) => (
          <li key={c.id} className="rounded-lg border border-blush-200 bg-white px-4 py-3 text-ink">
            {c.title} — {c.credits} credits, level: {c.level}
          </li>
        ))}
      </ul>
    </section>
  );
}

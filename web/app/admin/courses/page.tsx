import CourseAdmin from "@/components/CourseAdmin";
import { getJson } from "@/lib/api";
import type { Course } from "@/lib/types";

export default async function AdminCoursesPage() {
  const courses = await getJson<Course[]>("/courses?page_size=100&sort=title");
  return (
    <section>
      <h1 className="font-serif text-3xl text-ink">Course management</h1>
      <CourseAdmin courses={courses} />
    </section>
  );
}

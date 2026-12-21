import Link from "next/link";
import CourseCard from "@/components/CourseCard";
import { getJson } from "@/lib/api";
import { verifySession } from "@/lib/dal";
import { readToken } from "@/lib/session";
import type { Course } from "@/lib/types";

export default async function FavoritesPage() {
  const user = await verifySession("/favorites");
  if (user.studentId === null) {
    return <p className="text-ink-soft">Favorites are kept by students.</p>;
  }
  const courses = await getJson<Course[]>("/favorites", await readToken());

  return (
    <section>
      <h1 className="font-serif text-3xl text-ink">Favorites</h1>
      {courses.length === 0 ? (
        <p className="mt-4 text-ink-soft">
          Nothing here yet. Press “Add to favorites” on a course page.{" "}
          <Link href="/courses" className="text-rosewood underline">
            Open the catalog
          </Link>
        </p>
      ) : (
        <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {courses.map((course) => (
            <CourseCard key={course.id} course={course} favorite />
          ))}
        </div>
      )}
    </section>
  );
}

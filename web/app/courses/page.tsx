import Link from "next/link";
import CatalogControls from "@/components/CatalogControls";
import CourseCard from "@/components/CourseCard";
import { apiFetch, getJson } from "@/lib/api";
import { getUser } from "@/lib/dal";
import { readToken } from "@/lib/session";
import type { Course } from "@/lib/types";

const PAGE_SIZE = 8;

type Search = { level?: string; is_elective?: string; sort?: string; tag?: string; page?: string };

function link(search: Search, change: Partial<Search>) {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries({ ...search, ...change })) {
    if (value) params.set(key, value);
  }
  return `/courses?${params}`;
}

async function favoriteIds(): Promise<Set<string>> {
  const user = await getUser();
  if (user?.studentId == null) return new Set();
  const courses = await getJson<Course[]>("/favorites", await readToken());
  return new Set(courses.map((course) => course.id));
}

export default async function CoursesPage({ searchParams }: { searchParams: Promise<Search> }) {
  const search = await searchParams;
  const page = Math.max(1, Number(search.page) || 1);
  const params = new URLSearchParams({ page: String(page), page_size: String(PAGE_SIZE) });
  for (const key of ["level", "is_elective", "sort", "tag"] as const) {
    if (search[key]) params.set(key, search[key]);
  }
  const res = await apiFetch(`/courses?${params}`);
  const [tags, favorites] = await Promise.all([
    getJson<{ name: string; courses: number }[]>("/tags"),
    favoriteIds(),
  ]);

  if (res.status === 422) {
    return (
      <section>
        <h1 className="font-serif text-3xl text-ink">Courses</h1>
        <p role="alert" className="mt-4 text-rosewood">
          The filter has an unknown value.
        </p>
        <Link href="/courses" className="mt-2 inline-block text-rosewood underline">
          Reset the filter
        </Link>
      </section>
    );
  }
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  const courses: Course[] = await res.json();
  const total = Number(res.headers.get("x-total-count") ?? courses.length);
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <section>
      <h1 className="font-serif text-3xl text-ink">Courses</h1>
      <p className="mt-2 text-ink-soft">{total} courses found</p>
      <div className="mt-6 flex flex-col gap-4">
        <CatalogControls />
        <nav aria-label="Tags" className="flex flex-wrap gap-2">
          <Link
            href={link(search, { tag: undefined, page: undefined })}
            className={`rounded-full border px-3 py-1 text-sm ${!search.tag ? "border-rosewood bg-rosewood text-white" : "border-blush-300 bg-white text-ink-soft hover:bg-blush-100"}`}
          >
            all
          </Link>
          {tags.map((tag) => (
            <Link
              key={tag.name}
              href={link(search, { tag: tag.name, page: undefined })}
              className={`rounded-full border px-3 py-1 text-sm ${search.tag === tag.name ? "border-rosewood bg-rosewood text-white" : "border-blush-300 bg-white text-ink-soft hover:bg-blush-100"}`}
            >
              {tag.name} <span className="opacity-70">{tag.courses}</span>
            </Link>
          ))}
        </nav>
      </div>
      {courses.length === 0 ? (
        <p className="mt-8 text-ink-soft">
          Nothing matches this filter.{" "}
          <Link href="/courses" className="text-rosewood underline">
            Show all courses
          </Link>
        </p>
      ) : (
        <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {courses.map((course) => (
            <CourseCard key={course.id} course={course} favorite={favorites.has(course.id)} />
          ))}
        </div>
      )}
      {pages > 1 && (
        <nav aria-label="Pages" className="mt-8 flex items-center gap-3 text-sm">
          {page > 1 && (
            <Link href={link(search, { page: String(page - 1) })} className="text-rosewood underline">
              Previous
            </Link>
          )}
          <span className="text-ink-soft">
            Page {page} of {pages}
          </span>
          {page < pages && (
            <Link href={link(search, { page: String(page + 1) })} className="text-rosewood underline">
              Next
            </Link>
          )}
        </nav>
      )}
    </section>
  );
}

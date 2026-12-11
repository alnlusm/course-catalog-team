import Link from "next/link";
import { notFound } from "next/navigation";
import EnrollForm from "@/components/EnrollForm";
import LikeButton from "@/components/LikeButton";
import { getCourse } from "@/lib/courses";

export default async function CoursePage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const course = await getCourse(id);

  if (!course) {
    notFound();
  }

  return (
    <article className="max-w-2xl">
      <Link href="/courses" className="text-sm text-ink-soft hover:text-rosewood">
        ← All courses
      </Link>
      <h1 className="mt-4 font-serif text-3xl text-ink">{course.title}</h1>
      <p className="mt-4 leading-relaxed text-ink-soft">{course.description}</p>
      <div className="mt-6 flex flex-wrap items-center gap-3 text-sm">
        <span className="rounded-md bg-blush-100 px-3 py-1 text-rosewood">
          {course.credits} credits
        </span>
        {course.isElective && (
          <span className="rounded-md border border-blush-300 px-3 py-1 text-ink-soft">
            Elective
          </span>
        )}
      </div>
      <div className="mt-8">
        <LikeButton courseId={course.id} initialLikes={course.likes} />
      </div>
      <div className="mt-10 border-t border-blush-200 pt-6">
        <h2 className="mb-4 font-serif text-xl text-ink">Enroll in this course</h2>
        <EnrollForm courseId={course.id} />
      </div>
    </article>
  );
}

import Link from "next/link";

export default function NotFound() {
  return (
    <section className="max-w-2xl">
      <h1 className="font-serif text-3xl text-ink">Course not found</h1>
      <p className="mt-2 text-ink-soft">There is no course with this id.</p>
      <Link
        href="/courses"
        className="mt-6 inline-block text-rosewood underline underline-offset-4 hover:text-ink"
      >
        Back to courses
      </Link>
    </section>
  );
}

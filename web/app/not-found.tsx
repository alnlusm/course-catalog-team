import Link from "next/link";

export default function NotFound() {
  return (
    <section className="max-w-2xl">
      <h1 className="font-serif text-3xl text-ink">Page not found</h1>
      <p className="mt-2 text-ink-soft">This page does not exist or was removed.</p>
      <Link href="/courses" className="mt-6 inline-block text-rosewood underline underline-offset-4 hover:text-ink">
        Back to courses
      </Link>
    </section>
  );
}

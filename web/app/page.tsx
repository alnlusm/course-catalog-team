import Link from "next/link";

export default function HomePage() {
  return (
    <section className="max-w-2xl py-8">
      <p className="text-sm uppercase tracking-wide text-ink-soft">
        Advanced Web Technologies
      </p>
      <h1 className="mt-2 font-serif text-4xl text-ink">Course Catalog</h1>
      <p className="mt-4 leading-relaxed text-ink-soft">
        Welcome! Here you can find all the courses of our program: what each
        one is about, how many credits it gives and how many students liked it.
      </p>
      <Link
        href="/courses"
        className="mt-8 inline-block rounded-md border border-blush-300 bg-blush-100 px-5 py-2.5 text-rosewood transition-colors hover:bg-blush-200"
      >
        Browse courses
      </Link>
    </section>
  );
}

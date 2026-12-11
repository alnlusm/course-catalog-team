export default function AboutPage() {
  return (
    <section className="max-w-2xl">
      <h1 className="font-serif text-3xl text-ink">About</h1>
      <p className="mt-4 leading-relaxed text-ink-soft">
        This is a small course catalog built with Next.js, TypeScript and
        Tailwind CSS. It is the semester project for the &quot;Advanced Web
        Technologies&quot; course, and it will grow with every lab. For now the
        course data comes from mock functions in lib/courses.ts, later it will
        be replaced by a real FastAPI backend.
      </p>
    </section>
  );
}

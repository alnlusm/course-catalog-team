import Assistant from "@/components/Assistant";
import { getJson } from "@/lib/api";
import { verifySession } from "@/lib/dal";
import type { Course } from "@/lib/types";

export default async function AssistantPage() {
  await verifySession("/assistant");
  const courses = await getJson<Course[]>("/courses?page_size=100&sort=title");
  const titles = Object.fromEntries(courses.map((course) => [course.id, course.title]));

  return (
    <section className="mx-auto max-w-3xl">
      <h1 className="font-serif text-3xl text-ink">Assistant</h1>
      <p className="mt-2 mb-6 text-ink-soft">Find a course by your interests or ask a question about the catalog.</p>
      <Assistant titles={titles} />
    </section>
  );
}

import { gql } from "@/lib/graphql";

const MY_COURSES = `
  query MyCourses($id: ID!) {
    student(id: $id) {
      name
      enrollments { id course { title credits level } }
    }
  }
`;

type MyCourses = {
  student: {
    name: string;
    enrollments: {
      id: string;
      course: { title: string; credits: number; level: string };
    }[];
  } | null;
};

export default async function MyCoursesPage() {
  const { student } = await gql<MyCourses>(MY_COURSES, { id: "2" });
  if (student === null) throw new Error("Student not found");

  return (
    <section className="mx-auto max-w-2xl">
      <h1 className="font-serif text-3xl text-ink">My courses: {student.name}</h1>
      <p className="mt-2 text-sm text-ink-soft">Loaded over GraphQL</p>
      <ul className="mt-6 space-y-2">
        {student.enrollments.map(({ id, course }) => (
          <li key={id} className="rounded-lg border border-blush-200 bg-white px-4 py-3 text-ink">
            {course.title} — {course.credits} credits, level: {course.level}
          </li>
        ))}
      </ul>
    </section>
  );
}

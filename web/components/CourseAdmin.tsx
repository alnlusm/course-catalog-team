"use client";

import Link from "next/link";
import { useActionState, useEffect, useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { deleteCourse, saveCourse } from "@/app/admin/actions";
import type { ActionResult, Course } from "@/lib/types";

const input = "w-full rounded-lg border border-blush-200 bg-white px-3 py-2 text-ink";
const label = "flex flex-col gap-1 text-sm text-ink-soft";

function FieldError({ text }: { text?: string }) {
  return text ? <span role="alert" className="text-xs text-rosewood">{text}</span> : null;
}

function CourseForm({ course, onDone }: { course: Course | null; onDone: () => void }) {
  const [state, action, pending] = useActionState<ActionResult | undefined, FormData>(saveCourse, undefined);
  const errors = state?.fields ?? {};

  useEffect(() => {
    if (state?.ok) onDone();
  }, [state, onDone]);

  return (
    <form action={action} className="grid gap-3 rounded-lg border border-blush-200 bg-white p-5 sm:grid-cols-2">
      <h2 className="font-serif text-xl text-ink sm:col-span-2">{course ? `Edit: ${course.title}` : "New course"}</h2>
      <input type="hidden" name="mode" value={course ? "edit" : "create"} />
      <label className={label}>
        Id (slug, cannot be changed later)
        <input name="id" required maxLength={64} pattern="[a-z0-9]+(-[a-z0-9]+)*" defaultValue={course?.id} readOnly={course !== null} className={input} />
        <FieldError text={errors.id} />
      </label>
      <label className={label}>
        Title
        <input name="title" required minLength={3} maxLength={120} defaultValue={course?.title} className={input} />
        <FieldError text={errors.title} />
      </label>
      <label className={`${label} sm:col-span-2`}>
        Description
        <textarea name="description" maxLength={2000} rows={3} defaultValue={course?.description} className={input} />
        <FieldError text={errors.description} />
      </label>
      <label className={label}>
        Credits
        <input name="credits" type="number" min={1} required defaultValue={course?.credits ?? 3} className={input} />
        <FieldError text={errors.credits} />
      </label>
      <label className={label}>
        Level
        <select name="level" defaultValue={course?.level ?? "beginner"} className={input}>
          <option value="beginner">beginner</option>
          <option value="intermediate">intermediate</option>
          <option value="advanced">advanced</option>
        </select>
      </label>
      <label className={label}>
        Tags, separated by commas
        <input name="tags" defaultValue={course?.tags.join(", ")} className={input} />
        <FieldError text={errors.tags} />
      </label>
      <label className="flex items-center gap-2 self-end pb-2 text-sm text-ink">
        <input name="isElective" type="checkbox" defaultChecked={course?.isElective} className="size-4 accent-rosewood" />
        Elective
      </label>
      {state && !state.ok && <p role="alert" className="text-sm text-rosewood sm:col-span-2">{state.message}</p>}
      <div className="flex gap-2 sm:col-span-2">
        <button disabled={pending} className="rounded-lg bg-rosewood px-4 py-2 text-sm text-white disabled:opacity-60">
          {pending ? "Saving…" : "Save"}
        </button>
        {course && (
          <button type="button" onClick={onDone} className="rounded-lg border border-blush-300 px-4 py-2 text-sm text-rosewood">
            Cancel
          </button>
        )}
      </div>
    </form>
  );
}

export default function CourseAdmin({ courses }: { courses: Course[] }) {
  const router = useRouter();
  const [editing, setEditing] = useState<Course | null>(null);
  const [formKey, setFormKey] = useState(0);
  const [message, setMessage] = useState("");
  const [pending, startTransition] = useTransition();

  function done() {
    setEditing(null);
    setFormKey((key) => key + 1);
    router.refresh();
  }

  function remove(course: Course) {
    if (!window.confirm(`Delete "${course.title}" with all its lessons and videos?`)) return;
    setMessage("");
    startTransition(async () => {
      const result = await deleteCourse(course.id);
      setMessage(result.message ?? "");
      if (result.ok) router.refresh();
    });
  }

  return (
    <div className="mt-6 grid gap-6">
      <CourseForm key={`${editing?.id ?? "new"}-${formKey}`} course={editing} onDone={done} />
      {message && <p role="alert" className="text-sm text-rosewood">{message}</p>}
      <div className="overflow-x-auto rounded-lg border border-blush-200 bg-white">
        <table className="w-full text-left text-sm">
          <thead className="bg-blush-50 text-ink-soft">
            <tr>
              <th className="px-3 py-2">Course</th>
              <th className="px-3 py-2">Level</th>
              <th className="px-3 py-2">Lessons</th>
              <th className="px-3 py-2">Enrolled</th>
              <th className="px-3 py-2"><span className="sr-only">Actions</span></th>
            </tr>
          </thead>
          <tbody className="divide-y divide-blush-100">
            {courses.map((course) => (
              <tr key={course.id}>
                <td className="px-3 py-2 text-ink">
                  {course.title}
                  <div className="text-xs text-ink-soft">{course.id}</div>
                </td>
                <td className="px-3 py-2">{course.level}</td>
                <td className="px-3 py-2">{course.lessonsCount}</td>
                <td className="px-3 py-2">{course.enrolledCount}</td>
                <td className="px-3 py-2">
                  <div className="flex flex-wrap justify-end gap-2">
                    <Link href={`/admin/courses/${course.id}/lessons`} className="text-rosewood underline">
                      Lessons
                    </Link>
                    <button onClick={() => setEditing(course)} className="text-rosewood underline">
                      Edit
                    </button>
                    <button onClick={() => remove(course)} disabled={pending} className="text-rosewood underline disabled:opacity-60">
                      Delete
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

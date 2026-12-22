"use client";

import { useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { enrollInCourse } from "@/app/courses/actions";

export default function EnrollButton({ courseId, back }: { courseId: string; back: string }) {
  const router = useRouter();
  const [message, setMessage] = useState("");
  const [pending, startTransition] = useTransition();

  function enroll() {
    setMessage("");
    startTransition(async () => {
      const result = await enrollInCourse(courseId, back);
      if (result.ok) router.refresh();
      else setMessage(result.message ?? "Could not enroll");
    });
  }

  return (
    <div className="mt-4">
      <button onClick={enroll} disabled={pending} className="rounded-lg bg-rosewood px-4 py-2 text-white disabled:opacity-60">
        {pending ? "Enrolling…" : "Enroll"}
      </button>
      {message && (
        <p role="alert" className="mt-2 text-sm text-rosewood">
          {message}
        </p>
      )}
    </div>
  );
}

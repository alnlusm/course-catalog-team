"use client";

import { useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { setCompleted } from "@/app/courses/actions";

export default function CompletedToggle({ lessonId, initial }: { lessonId: number; initial: boolean }) {
  const router = useRouter();
  const [completed, setState] = useState(initial);
  const [message, setMessage] = useState("");
  const [pending, startTransition] = useTransition();

  function toggle() {
    setMessage("");
    startTransition(async () => {
      const result = await setCompleted(lessonId, !completed);
      if (result.ok) {
        setState(!completed);
        router.refresh();
      } else setMessage(result.message ?? "Could not save the mark");
    });
  }

  return (
    <div>
      <label className="inline-flex cursor-pointer items-center gap-2 text-ink">
        <input type="checkbox" checked={completed} onChange={toggle} disabled={pending} className="size-4 accent-rosewood" />
        Completed
      </label>
      {message && (
        <p role="alert" className="mt-1 text-sm text-rosewood">
          {message}
        </p>
      )}
    </div>
  );
}

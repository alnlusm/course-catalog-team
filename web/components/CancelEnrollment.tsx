"use client";

import { useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { cancelEnrollment } from "@/app/courses/actions";

export default function CancelEnrollment({ enrollmentId, title }: { enrollmentId: number; title: string }) {
  const router = useRouter();
  const [message, setMessage] = useState("");
  const [pending, startTransition] = useTransition();

  function cancel() {
    if (!window.confirm(`Cancel the enrollment in "${title}"?`)) return;
    setMessage("");
    startTransition(async () => {
      const result = await cancelEnrollment(enrollmentId);
      if (result.ok) router.refresh();
      else setMessage(result.message ?? "Could not cancel");
    });
  }

  return (
    <div>
      <button
        onClick={cancel}
        disabled={pending}
        className="rounded-lg border border-blush-300 bg-white px-3 py-1.5 text-sm text-rosewood hover:bg-blush-100 disabled:opacity-60"
      >
        Cancel enrollment
      </button>
      {message && (
        <p role="alert" className="mt-1 text-sm text-rosewood">
          {message}
        </p>
      )}
    </div>
  );
}

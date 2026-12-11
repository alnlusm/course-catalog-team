"use client";

import { useState, useTransition } from "react";
import { Button } from "@/components/ui/button";
import { enrollInCourse } from "@/app/courses/actions";

type EnrollFormProps = {
  courseId: string;
};

export default function EnrollForm({ courseId }: EnrollFormProps) {
  const [message, setMessage] = useState("");
  const [pending, startTransition] = useTransition();

  function handleClick() {
    setMessage("");
    startTransition(async () => {
      const result = await enrollInCourse(courseId);
      setMessage(result.message ?? "");
    });
  }

  return (
    <div className="flex max-w-sm flex-col gap-2">
      <Button
        onClick={handleClick}
        disabled={pending}
        className="bg-rosewood text-white hover:bg-rosewood/90"
      >
        {pending ? "Enrolling…" : "Enroll"}
      </Button>
      {message && (
        <p role="alert" className="text-sm text-rosewood">
          {message}
        </p>
      )}
    </div>
  );
}

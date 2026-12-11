"use client";

import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import type { Enrollment } from "@/lib/courses";

const API = process.env.NEXT_PUBLIC_API_URL;

type EnrollFormProps = {
  courseId: string;
};

type Status = "idle" | "sending" | "done" | "rejected" | "error";

export default function EnrollForm({ courseId }: EnrollFormProps) {
  const [studentName, setStudentName] = useState("");
  const [status, setStatus] = useState<Status>("idle");
  const [message, setMessage] = useState("");

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setStatus("sending");
    try {
      const res = await fetch(`${API}/enrollments`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ courseId, studentName }),
      });
      if (res.status === 422) {
        const body = await res.json();
        setMessage(body.detail[0].msg);
        setStatus("rejected");
        return;
      }
      if (!res.ok) throw new Error(`API error: ${res.status}`);
      const enrollment: Enrollment = await res.json();
      setMessage(`Enrollment number: ${enrollment.id}`);
      setStatus("done");
    } catch {
      setStatus("error");
    }
  }

  return (
    <form onSubmit={handleSubmit} className="flex max-w-sm flex-col gap-2">
      <label htmlFor="studentName" className="text-sm text-ink-soft">
        Your name
      </label>
      <input
        id="studentName"
        value={studentName}
        onChange={(e) => setStudentName(e.target.value)}
        className="rounded-md border border-blush-300 bg-white px-3 py-2 text-ink outline-none focus:border-blush-400"
      />
      <Button
        type="submit"
        disabled={status === "sending"}
        className="bg-rosewood text-white hover:bg-rosewood/90"
      >
        Enroll
      </Button>
      {status === "done" && <p className="text-sm text-ink">You are enrolled. {message}</p>}
      {status === "rejected" && (
        <p className="text-sm text-rosewood">The server rejected the data: {message}</p>
      )}
      {status === "error" && (
        <p className="text-sm text-rosewood">Could not submit the enrollment</p>
      )}
    </form>
  );
}

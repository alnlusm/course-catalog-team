"use client";

import { useRef, useState, useTransition, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { deleteLesson, saveLesson } from "@/app/admin/actions";
import { duration, megabytes } from "@/lib/format";
import type { Lesson } from "@/lib/types";

const input = "w-full rounded-lg border border-blush-200 bg-white px-3 py-2 text-ink";
const label = "flex flex-col gap-1 text-sm text-ink-soft";
const link = "text-rosewood underline disabled:opacity-60";

async function upload(lessonId: number, file: File): Promise<string | null> {
  try {
    const res = await fetch(`/api/admin/lessons/${lessonId}/video`, { method: "PUT", body: file });
    if (res.ok) return null;
    const problem: { detail?: string } = await res.json().catch(() => ({}));
    return problem.detail ?? `Upload failed (${res.status})`;
  } catch {
    return "The connection was lost during the upload";
  }
}

type Props = { courseId: string; lessons: Lesson[]; maxMb: number };

export default function LessonAdmin({ courseId, lessons, maxMb }: Props) {
  const router = useRouter();
  const [editing, setEditing] = useState<Lesson | null>(null);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [message, setMessage] = useState("");
  const [uploading, setUploading] = useState<number | null>(null);
  const [pending, startTransition] = useTransition();
  const formRef = useRef<HTMLFormElement>(null);
  const pickers = useRef<Record<number, HTMLInputElement | null>>({});

  function sendFile(lessonId: number, file: File) {
    if (file.size > maxMb * 1024 * 1024) {
      setMessage(`The file is larger than ${maxMb} MB`);
      return;
    }
    setMessage("");
    setUploading(lessonId);
    startTransition(async () => {
      const error = await upload(lessonId, file);
      setUploading(null);
      setMessage(error ?? "Video uploaded");
      router.refresh();
    });
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const position = String(form.get("position") ?? "");
    const values = {
      title: String(form.get("title") ?? "").trim(),
      description: String(form.get("description") ?? "").trim(),
      durationSeconds: Number(form.get("minutes") || 0) * 60 + Number(form.get("seconds") || 0),
      position: position ? Number(position) : null,
      isPreview: form.get("isPreview") === "on",
    };
    const file = form.get("file");
    setErrors({});
    setMessage("");
    startTransition(async () => {
      const result = await saveLesson(courseId, editing?.id ?? null, values);
      if (!result.ok || !result.lesson) {
        setErrors(result.fields ?? {});
        setMessage(result.message ?? "Could not save the lesson");
        return;
      }
      if (file instanceof File && file.size > 0) {
        setUploading(result.lesson.id);
        const error = await upload(result.lesson.id, file);
        setUploading(null);
        setMessage(error ? `The lesson is saved as a draft: ${error}` : "Lesson saved with the video");
      } else setMessage("Lesson saved");
      setEditing(null);
      formRef.current?.reset();
      router.refresh();
    });
  }

  function remove(lesson: Lesson) {
    if (!window.confirm(`Delete the lesson "${lesson.title}" with its video?`)) return;
    startTransition(async () => {
      const result = await deleteLesson(lesson.id);
      setMessage(result.ok ? "Lesson deleted" : result.message ?? "Could not delete");
      router.refresh();
    });
  }

  const busy = pending || uploading !== null;
  const minutes = editing ? Math.floor(editing.durationSeconds / 60) : "";
  const seconds = editing ? editing.durationSeconds % 60 : "";

  return (
    <div className="mt-6 grid gap-6">
      <form key={editing?.id ?? "new"} ref={formRef} onSubmit={submit} className="grid gap-3 rounded-lg border border-blush-200 bg-white p-5 sm:grid-cols-4">
        <h2 className="font-serif text-xl text-ink sm:col-span-4">{editing ? `Edit: ${editing.title}` : "New lesson"}</h2>
        <label className={`${label} sm:col-span-3`}>
          Title
          <input name="title" required minLength={3} maxLength={120} defaultValue={editing?.title} className={input} />
          {errors.title && <span role="alert" className="text-xs text-rosewood">{errors.title}</span>}
        </label>
        <label className={label}>
          Order
          <input name="position" type="number" min={1} placeholder="last" defaultValue={editing?.position} className={input} />
          {errors.position && <span role="alert" className="text-xs text-rosewood">{errors.position}</span>}
        </label>
        <label className={`${label} sm:col-span-4`}>
          Description
          <textarea name="description" maxLength={2000} rows={2} defaultValue={editing?.description} className={input} />
        </label>
        <label className={label}>
          Minutes
          <input name="minutes" type="number" min={0} max={360} defaultValue={minutes} className={input} />
        </label>
        <label className={label}>
          Seconds
          <input name="seconds" type="number" min={0} max={59} defaultValue={seconds} className={input} />
          {errors.durationSeconds && <span role="alert" className="text-xs text-rosewood">{errors.durationSeconds}</span>}
        </label>
        <label className="flex items-center gap-2 self-end pb-2 text-sm text-ink sm:col-span-2">
          <input name="isPreview" type="checkbox" defaultChecked={editing?.isPreview} className="size-4 accent-rosewood" />
          Preview (open to every signed-in user)
        </label>
        {!editing && (
          <label className={`${label} sm:col-span-4`}>
            Video: MP4 or WebM, up to {maxMb} MB
            <input name="file" type="file" accept="video/mp4,video/webm" className="text-sm text-ink" />
          </label>
        )}
        <div className="flex items-center gap-2 sm:col-span-4">
          <button disabled={busy} className="rounded-lg bg-rosewood px-4 py-2 text-sm text-white disabled:opacity-60">
            {uploading !== null ? "Uploading…" : pending ? "Saving…" : "Save"}
          </button>
          {editing && (
            <button type="button" onClick={() => setEditing(null)} className="rounded-lg border border-blush-300 px-4 py-2 text-sm text-rosewood">
              Cancel
            </button>
          )}
        </div>
      </form>

      {message && <p role="alert" className="text-sm text-rosewood">{message}</p>}

      {lessons.length === 0 ? (
        <p className="text-ink-soft">No lessons yet. Create the first one with the form above.</p>
      ) : (
        <div className="overflow-x-auto rounded-lg border border-blush-200 bg-white">
          <table className="w-full text-left text-sm">
            <thead className="bg-blush-50 text-ink-soft">
              <tr>
                <th className="px-3 py-2">#</th>
                <th className="px-3 py-2">Title</th>
                <th className="px-3 py-2">Duration</th>
                <th className="px-3 py-2">Video</th>
                <th className="px-3 py-2">Preview</th>
                <th className="px-3 py-2"><span className="sr-only">Actions</span></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-blush-100">
              {lessons.map((lesson) => (
                <tr key={lesson.id}>
                  <td className="px-3 py-2">{lesson.position}</td>
                  <td className="px-3 py-2 text-ink">{lesson.title}</td>
                  <td className="px-3 py-2">{duration(lesson.durationSeconds)}</td>
                  <td className="px-3 py-2">
                    {uploading === lesson.id ? "uploading…" : lesson.hasVideo ? `${lesson.videoType}, ${megabytes(lesson.videoSize ?? 0)}` : <span className="text-rosewood">no video</span>}
                  </td>
                  <td className="px-3 py-2">{lesson.isPreview ? "yes" : ""}</td>
                  <td className="px-3 py-2">
                    <div className="flex flex-wrap justify-end gap-2">
                      <input
                        ref={(el) => {
                          pickers.current[lesson.id] = el;
                        }}
                        type="file"
                        accept="video/mp4,video/webm"
                        aria-label={`Video file for ${lesson.title}`}
                        className="hidden"
                        onChange={(e) => {
                          const file = e.target.files?.[0];
                          if (file) sendFile(lesson.id, file);
                          e.target.value = "";
                        }}
                      />
                      <button disabled={busy} onClick={() => pickers.current[lesson.id]?.click()} className={link}>
                        {lesson.hasVideo ? "Replace video" : "Upload video"}
                      </button>
                      <button disabled={busy} onClick={() => setEditing(lesson)} className={link}>
                        Edit
                      </button>
                      <button disabled={busy} onClick={() => remove(lesson)} className={link}>
                        Delete
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

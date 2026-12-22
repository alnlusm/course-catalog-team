"use client";

import { useState } from "react";

export default function LessonPlayer({ lessonId }: { lessonId: number }) {
  const [failed, setFailed] = useState(false);
  if (failed) {
    return (
      <p role="alert" className="rounded-lg border border-blush-200 bg-white p-6 text-rosewood">
        The video could not be loaded. Refresh the page or try again later.
      </p>
    );
  }
  return (
    <video
      controls
      preload="metadata"
      src={`/api/lessons/${lessonId}/video`}
      onError={() => setFailed(true)}
      className="aspect-video w-full rounded-lg bg-ink"
    />
  );
}

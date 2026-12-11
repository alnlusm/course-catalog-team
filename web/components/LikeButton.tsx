"use client";

import { useState, useTransition } from "react";
import { Button } from "@/components/ui/button";
import { likeCourse } from "@/app/courses/actions";

type LikeButtonProps = {
  courseId: string;
  initialLikes: number;
};

export default function LikeButton({ courseId, initialLikes }: LikeButtonProps) {
  const [likes, setLikes] = useState<number>(initialLikes);
  const [message, setMessage] = useState("");
  const [pending, startTransition] = useTransition();

  function handleClick() {
    setMessage("");
    startTransition(async () => {
      const result = await likeCourse(courseId);
      if (result.ok && result.likes !== undefined) setLikes(result.likes);
      else setMessage(result.message ?? "Failed to like the course");
    });
  }

  return (
    <div>
      <Button
        variant="outline"
        onClick={handleClick}
        disabled={pending}
        className="border-blush-300 bg-blush-100 text-rosewood hover:bg-blush-200 hover:text-rosewood"
      >
        ♥ <span aria-live="polite">{likes}</span>
      </Button>
      {message && (
        <p role="alert" className="mt-2 text-sm text-rosewood">
          {message}
        </p>
      )}
    </div>
  );
}

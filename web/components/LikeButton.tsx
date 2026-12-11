"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import type { Course } from "@/lib/courses";

const API = process.env.NEXT_PUBLIC_API_URL;

type LikeButtonProps = {
  courseId: string;
  initialLikes: number;
};

export default function LikeButton({ courseId, initialLikes }: LikeButtonProps) {
  const [likes, setLikes] = useState<number>(initialLikes);
  const [failed, setFailed] = useState(false);

  async function handleClick() {
    setFailed(false);
    try {
      const res = await fetch(`${API}/courses/${courseId}/like`, {
        method: "POST",
      });
      if (!res.ok) throw new Error(`API error: ${res.status}`);
      const course: Course = await res.json();
      setLikes(course.likes);
    } catch {
      setFailed(true);
    }
  }

  return (
    <div>
      <Button
        variant="outline"
        onClick={handleClick}
        className="border-blush-300 bg-blush-100 text-rosewood hover:bg-blush-200 hover:text-rosewood"
      >
        ♥ {likes}
      </Button>
      {failed && <p className="mt-2 text-sm text-rosewood">Failed to like the course</p>}
    </div>
  );
}

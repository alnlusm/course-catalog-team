import Link from "next/link";
import { Heart } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { duration } from "@/lib/format";
import type { Course } from "@/lib/types";

export default function CourseCard({ course, favorite = false }: { course: Course; favorite?: boolean }) {
  return (
    <Link href={`/courses/${course.id}`} className="rounded-xl focus-visible:outline-2 focus-visible:outline-rosewood">
      <Card className="h-full shadow-none transition hover:border-blush-400 hover:shadow-md">
        <CardHeader>
          <CardTitle className="flex items-start justify-between gap-2 text-base font-medium text-ink">
            {course.title}
            {favorite && <Heart aria-label="In favorites" className="size-4 shrink-0 fill-rosewood text-rosewood" />}
          </CardTitle>
        </CardHeader>
        <CardContent className="flex flex-1 flex-col gap-3">
          <p className="line-clamp-3 text-sm leading-relaxed text-ink-soft">{course.description}</p>
          {course.tags.length > 0 && (
            <ul className="flex flex-wrap gap-1">
              {course.tags.map((tag) => (
                <li key={tag} className="rounded bg-blush-100 px-2 py-0.5 text-xs text-rosewood">
                  {tag}
                </li>
              ))}
            </ul>
          )}
          <div className="mt-auto flex flex-col gap-1 border-t border-blush-100 pt-3 text-sm text-ink-soft">
            <span>
              {course.lessonsCount > 0
                ? `${course.lessonsCount} lessons · ${duration(course.durationSeconds)}`
                : "Lessons coming soon"}
            </span>
            <div className="flex justify-between">
              <span>
                {course.level} · {course.credits} cr.
              </span>
              <span>♥ {course.likes}</span>
            </div>
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}

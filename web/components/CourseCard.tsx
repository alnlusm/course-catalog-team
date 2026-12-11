import Link from "next/link";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

type CourseCardProps = {
  id: string;
  title: string;
  description: string;
  credits: number;
  likes: number;
};

export default function CourseCard({
  id,
  title,
  description,
  credits,
  likes,
}: CourseCardProps) {
  return (
    <Link href={`/courses/${id}`}>
      <Card className="h-full shadow-none transition hover:border-blush-400 hover:shadow-md">
        <CardHeader>
          <CardTitle className="text-base font-medium text-ink">{title}</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-1 flex-col gap-3">
          <p className="text-sm leading-relaxed text-ink-soft">{description}</p>
          <div className="mt-auto flex items-center justify-between">
            <span className="text-sm text-ink-soft">{credits} credits</span>
            <Button variant="ghost" size="sm" className="text-rosewood">
              ♥ {likes}
            </Button>
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}

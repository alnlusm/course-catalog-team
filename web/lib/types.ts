export type Level = "beginner" | "intermediate" | "advanced";

export type Course = {
  id: string;
  title: string;
  description: string;
  credits: number;
  isElective: boolean;
  likes: number;
  level: Level;
  lessonsCount: number;
  durationSeconds: number;
  enrolledCount: number;
  tags: string[];
};

export type Lesson = {
  id: number;
  position: number;
  title: string;
  durationSeconds: number;
  isPreview: boolean;
  description?: string;
  hasVideo?: boolean;
  videoType?: string | null;
  videoSize?: number | null;
};

export type LessonDetail = {
  id: number;
  courseId: string;
  position: number;
  title: string;
  description: string;
  durationSeconds: number;
  isPreview: boolean;
  hasVideo: boolean;
};

export type Progress = {
  completedLessonIds: number[];
  completedLessons: number;
  totalLessons: number;
  percent: number;
  nextLessonId: number | null;
};

export type Problem = {
  title?: string;
  detail?: string;
  errors?: { field: string; message: string }[];
};

export type ActionResult = {
  ok: boolean;
  message?: string;
  fields?: Record<string, string>;
};

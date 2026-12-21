"use client";

import { useEffect, useRef, useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { Heart } from "lucide-react";
import { cancelEnrollment, enrollInCourse, getTicket, likeCourse, readCounters, setFavorite } from "@/app/courses/actions";

type Props = {
  courseId: string;
  likes: number;
  enrolled: number;
  signedIn: boolean;
  isStudent: boolean;
  enrollmentId: number | null;
  favorite: boolean;
};

type Status = "offline" | "online" | "reconnecting";

const WS_URL = process.env.NEXT_PUBLIC_WS_URL;
const button = "rounded-lg border px-4 py-2 text-sm transition-colors disabled:opacity-60";

export default function CourseLive(props: Props) {
  const router = useRouter();
  const [likes, setLikes] = useState(props.likes);
  const [enrolled, setEnrolled] = useState(props.enrolled);
  const [enrollmentId, setEnrollmentId] = useState(props.enrollmentId);
  const [favorite, setFavoriteState] = useState(props.favorite);
  const [status, setStatus] = useState<Status>("offline");
  const [message, setMessage] = useState("");
  const [pending, startTransition] = useTransition();
  const courseId = props.courseId;
  const signedIn = props.signedIn;
  const closed = useRef(false);

  useEffect(() => {
    if (!signedIn || !WS_URL) return;
    closed.current = false;
    let socket: WebSocket | null = null;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let ping: ReturnType<typeof setInterval> | undefined;
    let delay = 1000;
    let hadConnection = false;

    async function connect() {
      const ticket = await getTicket().catch(() => null);
      if (closed.current) return;
      if (!ticket) {
        retry();
        return;
      }
      socket = new WebSocket(`${WS_URL}?ticket=${encodeURIComponent(ticket)}`);
      socket.onopen = async () => {
        setStatus("online");
        delay = 1000;
        ping = setInterval(() => socket?.send(JSON.stringify({ type: "ping" })), 25000);
        if (hadConnection) {
          const fresh = await readCounters(courseId).catch(() => null);
          if (fresh) {
            setLikes(fresh.likes);
            setEnrolled(fresh.enrolled);
          }
        }
        hadConnection = true;
      };
      socket.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.courseId !== courseId) return;
        if (data.type === "course.liked") setLikes(data.likes);
        if (data.type === "enrollment.created" || data.type === "enrollment.deleted") setEnrolled(data.enrolled);
        if (data.type === "course.updated" || data.type === "course.deleted") router.refresh();
      };
      socket.onclose = () => {
        clearInterval(ping);
        if (!closed.current) retry();
      };
    }

    function retry() {
      setStatus("reconnecting");
      timer = setTimeout(connect, delay);
      delay = Math.min(delay * 2, 30000);
    }

    connect();
    return () => {
      closed.current = true;
      clearTimeout(timer);
      clearInterval(ping);
      socket?.close();
    };
  }, [signedIn, courseId, router]);

  function like() {
    setMessage("");
    startTransition(async () => {
      const result = await likeCourse(courseId);
      if (result.ok && result.likes !== undefined) setLikes(result.likes);
      else setMessage(result.message ?? "Could not like the course");
    });
  }

  function enroll() {
    setMessage("");
    startTransition(async () => {
      const result = await enrollInCourse(courseId);
      if (result.ok && result.enrollmentId) {
        setEnrollmentId(result.enrollmentId);
        setEnrolled((n) => n + 1);
        router.refresh();
      } else setMessage(result.message ?? "Could not enroll");
    });
  }

  function cancel() {
    if (enrollmentId === null || !window.confirm("Cancel the enrollment in this course?")) return;
    setMessage("");
    startTransition(async () => {
      const result = await cancelEnrollment(enrollmentId);
      if (result.ok) {
        setEnrollmentId(null);
        setEnrolled((n) => Math.max(0, n - 1));
        router.refresh();
      } else setMessage(result.message ?? "Could not cancel");
    });
  }

  function toggleFavorite() {
    setMessage("");
    startTransition(async () => {
      const result = await setFavorite(courseId, !favorite);
      if (result.ok) setFavoriteState(!favorite);
      else setMessage(result.message ?? "Could not update favorites");
    });
  }

  return (
    <div className="flex flex-col gap-3">
      <p className="text-sm text-ink-soft">
        <span aria-live="polite">
          {enrolled} enrolled · {likes} likes
        </span>
        {signedIn && (
          <span className="ml-3 text-xs">
            {status === "online" ? "online" : status === "reconnecting" ? "reconnecting…" : ""}
          </span>
        )}
      </p>
      <div className="flex flex-wrap gap-2">
        <button
          onClick={like}
          disabled={pending}
          className={`${button} border-blush-300 bg-blush-100 text-rosewood hover:bg-blush-200`}
        >
          ♥ Like
        </button>
        {enrollmentId === null ? (
          <button
            onClick={enroll}
            disabled={pending || (signedIn && !props.isStudent)}
            className={`${button} border-rosewood bg-rosewood text-white hover:bg-rosewood/90`}
          >
            Enroll
          </button>
        ) : (
          <button
            onClick={cancel}
            disabled={pending}
            className={`${button} border-blush-300 bg-white text-rosewood hover:bg-blush-100`}
          >
            Cancel enrollment
          </button>
        )}
        {(!signedIn || props.isStudent) && (
          <button
            onClick={toggleFavorite}
            disabled={pending}
            aria-pressed={favorite}
            className={`${button} flex items-center gap-1 border-blush-300 bg-white text-rosewood hover:bg-blush-100`}
          >
            <Heart className={`size-4 ${favorite ? "fill-rosewood" : ""}`} />
            {favorite ? "In favorites" : "Add to favorites"}
          </button>
        )}
      </div>
      {message && (
        <p role="alert" className="text-sm text-rosewood">
          {message}
        </p>
      )}
    </div>
  );
}

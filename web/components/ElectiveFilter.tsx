"use client";

import { useState } from "react";
import useSWR from "swr";
import type { Course } from "@/lib/courses";

const API = process.env.NEXT_PUBLIC_API_URL;

async function fetcher(url: string): Promise<Course[]> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export default function ElectiveFilter() {
  const [onlyElective, setOnlyElective] = useState(false);
  const query = onlyElective ? "?is_elective=true" : "";
  const { data, error, isLoading } = useSWR(`${API}/courses${query}`, fetcher);

  return (
    <div>
      <label className="mb-4 flex items-center gap-2 text-ink">
        <input
          type="checkbox"
          checked={onlyElective}
          onChange={(e) => setOnlyElective(e.target.checked)}
          className="size-4 accent-rosewood"
        />
        Electives only
      </label>
      {error && <p className="text-rosewood">Failed to load courses</p>}
      {isLoading && <p className="text-ink-soft">Loading...</p>}
      {data && (
        <ul className="divide-y divide-blush-200 rounded-lg border border-blush-200 bg-white">
          {data.map((c) => (
            <li key={c.id} className="px-4 py-3 text-ink">
              {c.title}
              <span className="text-ink-soft"> — {c.credits} cr.</span>
              {c.isElective && <span className="text-rosewood"> · elective</span>}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

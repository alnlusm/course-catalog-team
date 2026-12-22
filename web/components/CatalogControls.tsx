"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";

const select = "rounded-lg border border-blush-200 bg-white px-3 py-2 text-sm text-ink";

export default function CatalogControls() {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();

  function update(name: string, value: string) {
    const next = new URLSearchParams(params);
    if (value) next.set(name, value);
    else next.delete(name);
    next.delete("page");
    router.push(`${pathname}?${next}`);
  }

  return (
    <div className="flex flex-wrap items-end gap-3">
      <label className="flex flex-col gap-1 text-sm text-ink-soft">
        Level
        <select className={select} value={params.get("level") ?? ""} onChange={(e) => update("level", e.target.value)}>
          <option value="">Any</option>
          <option value="beginner">Beginner</option>
          <option value="intermediate">Intermediate</option>
          <option value="advanced">Advanced</option>
        </select>
      </label>
      <label className="flex flex-col gap-1 text-sm text-ink-soft">
        Type
        <select
          className={select}
          value={params.get("is_elective") ?? ""}
          onChange={(e) => update("is_elective", e.target.value)}
        >
          <option value="">All courses</option>
          <option value="true">Electives</option>
          <option value="false">Required</option>
        </select>
      </label>
      <label className="flex flex-col gap-1 text-sm text-ink-soft">
        Sort
        <select className={select} value={params.get("sort") ?? "popular"} onChange={(e) => update("sort", e.target.value)}>
          <option value="popular">Popular first</option>
          <option value="title">By title</option>
        </select>
      </label>
    </div>
  );
}

"use client";

import Link from "next/link";
import { useState, useTransition, type FormEvent } from "react";
import { ask, recommend, search, type Found, type Recommendation } from "@/app/assistant/actions";

const input = "w-full rounded-lg border border-blush-200 bg-white px-3 py-2 text-ink";
const submit = "rounded-lg bg-rosewood px-4 py-2 text-sm text-white disabled:opacity-60";

function Block({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="rounded-lg border border-blush-200 bg-white p-5">
      <h2 className="font-serif text-xl text-ink">{title}</h2>
      {children}
    </section>
  );
}

function useRequest<T>() {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");
  const [pending, startTransition] = useTransition();
  function run(call: () => Promise<{ ok: true; data: T } | { ok: false; message: string }>) {
    setError("");
    startTransition(async () => {
      const result = await call();
      if (result.ok) setData(result.data);
      else {
        setData(null);
        setError(result.message);
      }
    });
  }
  return { data, error, pending, run };
}

function Sources({ items }: { items: Found[] }) {
  return (
    <ul className="mt-3 space-y-1">
      {items.map((item) => (
        <li key={item.courseId}>
          <Link href={`/courses/${item.courseId}`} className="text-rosewood underline">
            {item.title}
          </Link>{" "}
          <span className="text-xs text-ink-soft">{item.score.toFixed(2)}</span>
        </li>
      ))}
    </ul>
  );
}

export default function Assistant({ titles }: { titles: Record<string, string> }) {
  const [interests, setInterests] = useState("");
  const [question, setQuestion] = useState("");
  const [query, setQuery] = useState("");
  const rec = useRequest<{ recommendations: Recommendation[]; mode: string; model: string }>();
  const answer = useRequest<{ answer: string; sources: Found[] }>();
  const found = useRequest<Found[]>();

  function onRecommend(event: FormEvent) {
    event.preventDefault();
    rec.run(() => recommend(interests));
  }
  function onAsk(event: FormEvent) {
    event.preventDefault();
    answer.run(() => ask(question));
  }
  function onSearch(event: FormEvent) {
    event.preventDefault();
    found.run(() => search(query));
  }

  return (
    <div className="grid gap-6">
      <Block title="Recommendations">
        <form onSubmit={onRecommend} className="mt-3 flex flex-col gap-2">
          <label htmlFor="interests" className="text-sm text-ink-soft">
            What are you interested in?
          </label>
          <textarea id="interests" value={interests} onChange={(e) => setInterests(e.target.value)} minLength={3} maxLength={500} required rows={3} className={input} />
          <div>
            <button disabled={rec.pending} className={submit}>
              {rec.pending ? "Thinking…" : "Recommend"}
            </button>
          </div>
        </form>
        {rec.error && <p role="alert" className="mt-3 text-sm text-rosewood">{rec.error}</p>}
        {rec.data && (
          <ul className="mt-4 space-y-2">
            {rec.data.recommendations.map((item) => (
              <li key={item.courseId}>
                <Link href={`/courses/${item.courseId}`} className="font-medium text-rosewood underline">
                  {titles[item.courseId] ?? item.courseId}
                </Link>
                <p className="text-sm text-ink-soft">{item.reason}</p>
              </li>
            ))}
            <li className="text-xs text-ink-soft">mode: {rec.data.mode}, model: {rec.data.model}</li>
          </ul>
        )}
      </Block>

      <Block title="Ask about the catalog">
        <form onSubmit={onAsk} className="mt-3 flex flex-col gap-2">
          <label htmlFor="question" className="text-sm text-ink-soft">
            Your question
          </label>
          <input id="question" value={question} onChange={(e) => setQuestion(e.target.value)} minLength={3} maxLength={500} required className={input} />
          <div>
            <button disabled={answer.pending} className={submit}>
              {answer.pending ? "Looking…" : "Ask"}
            </button>
          </div>
        </form>
        {answer.error && <p role="alert" className="mt-3 text-sm text-rosewood">{answer.error}</p>}
        {answer.data && (
          <div className="mt-4">
            <p className="whitespace-pre-line text-ink">{answer.data.answer}</p>
            {answer.data.sources.length > 0 && <Sources items={answer.data.sources} />}
          </div>
        )}
      </Block>

      <Block title="Search by meaning">
        <form onSubmit={onSearch} className="mt-3 flex gap-2">
          <label htmlFor="query" className="sr-only">
            Search query
          </label>
          <input id="query" type="search" value={query} onChange={(e) => setQuery(e.target.value)} minLength={2} maxLength={200} required className={input} />
          <button disabled={found.pending} className={submit}>
            {found.pending ? "…" : "Search"}
          </button>
        </form>
        {found.error && <p role="alert" className="mt-3 text-sm text-rosewood">{found.error}</p>}
        {found.data && (found.data.length === 0 ? <p className="mt-3 text-sm text-ink-soft">Nothing similar found. Try other words.</p> : <Sources items={found.data} />)}
      </Block>
    </div>
  );
}

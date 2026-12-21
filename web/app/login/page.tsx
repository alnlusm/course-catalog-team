"use client";

import { use, useActionState } from "react";
import Link from "next/link";
import { login } from "./actions";

type Props = { searchParams: Promise<{ next?: string; expired?: string }> };

export default function LoginPage({ searchParams }: Props) {
  const { next, expired } = use(searchParams);
  const [state, action, pending] = useActionState(login, undefined);

  return (
    <section className="mx-auto max-w-sm">
      <h1 className="font-serif text-3xl text-ink">Log in</h1>
      {next && (
        <p role="alert" className="mt-2 text-sm text-rosewood">
          {expired ? "Session expired. Please sign in again" : "Please sign in to continue"}
        </p>
      )}
      <form action={action} className="mt-6 flex flex-col gap-3">
        <input type="hidden" name="next" value={next ?? ""} />
        <label htmlFor="email" className="text-sm text-ink-soft">
          E-mail
        </label>
        <input
          id="email"
          name="email"
          type="email"
          autoComplete="username"
          required
          placeholder="E-mail"
          defaultValue={state?.email}
          className="rounded-lg border border-blush-200 bg-white px-3 py-2 text-ink"
        />
        <label htmlFor="password" className="text-sm text-ink-soft">
          Password
        </label>
        <input
          id="password"
          name="password"
          type="password"
          autoComplete="current-password"
          required
          placeholder="Password"
          className="rounded-lg border border-blush-200 bg-white px-3 py-2 text-ink"
        />
        {state?.error && (
          <p role="alert" className="text-sm text-red-600">
            {state.error}
          </p>
        )}
        <button
          disabled={pending}
          className="rounded-lg bg-rosewood px-3 py-2 text-white disabled:opacity-60"
        >
          Log in
        </button>
      </form>
      <p className="mt-4 text-sm text-ink-soft">
        No account?{" "}
        <Link href="/register" className="text-rosewood underline">
          Register
        </Link>
      </p>
    </section>
  );
}

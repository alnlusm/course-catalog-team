"use client";

import { useActionState } from "react";
import { login } from "./actions";

export default function LoginPage() {
  const [state, action, pending] = useActionState(login, undefined);

  return (
    <section className="mx-auto max-w-sm">
      <h1 className="font-serif text-3xl text-ink">Log in</h1>
      <form action={action} className="mt-6 flex flex-col gap-3">
        <input
          name="email"
          type="email"
          autoComplete="username"
          required
          placeholder="E-mail"
          defaultValue={state?.email}
          className="rounded-lg border border-blush-200 bg-white px-3 py-2 text-ink"
        />
        <input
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
    </section>
  );
}

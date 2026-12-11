"use client";

import { useActionState } from "react";
import { register } from "./actions";

const input = "rounded-lg border border-blush-200 bg-white px-3 py-2 text-ink";

export default function RegisterPage() {
  const [state, action, pending] = useActionState(register, undefined);
  const errors = state?.errors ?? {};

  return (
    <section className="mx-auto max-w-sm">
      <h1 className="font-serif text-3xl text-ink">Register</h1>
      <form action={action} className="mt-6 flex flex-col gap-2">
        <label htmlFor="name" className="text-sm text-ink-soft">Name</label>
        <input id="name" name="name" required minLength={2} autoComplete="name"
          defaultValue={state?.name} className={input} />
        {errors.name && <p role="alert" className="text-sm text-red-600">{errors.name}</p>}

        <label htmlFor="email" className="text-sm text-ink-soft">E-mail</label>
        <input id="email" name="email" type="email" required autoComplete="email"
          defaultValue={state?.email} className={input} />
        {errors.email && <p role="alert" className="text-sm text-red-600">{errors.email}</p>}

        <label htmlFor="password" className="text-sm text-ink-soft">
          Password (15–128 characters)
        </label>
        <input id="password" name="password" type="password" required minLength={15}
          maxLength={128} autoComplete="new-password" className={input} />
        {errors.password && (
          <p role="alert" className="text-sm text-red-600">{errors.password}</p>
        )}

        {state?.error && <p role="alert" className="text-sm text-red-600">{state.error}</p>}
        <button disabled={pending}
          className="mt-2 rounded-lg bg-rosewood px-3 py-2 text-white disabled:opacity-60">
          {pending ? "Creating account…" : "Create account"}
        </button>
      </form>
    </section>
  );
}

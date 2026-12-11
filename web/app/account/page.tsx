import { verifySession } from "@/lib/dal";
import { logout } from "./actions";

export default async function AccountPage() {
  const user = await verifySession();

  return (
    <section className="mx-auto max-w-2xl">
      <h1 className="font-serif text-3xl text-ink">Account</h1>
      <p className="mt-2 text-ink-soft">
        {user.email} · role: {user.role}
      </p>
      <form action={logout} className="mt-6">
        <button className="rounded-lg border border-blush-200 bg-white px-3 py-1.5 text-rosewood hover:bg-blush-100">
          Log out
        </button>
      </form>
    </section>
  );
}

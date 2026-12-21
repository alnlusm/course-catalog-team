import Link from "next/link";
import { verifySession } from "@/lib/dal";

export default async function AdminLayout({ children }: { children: React.ReactNode }) {
  const user = await verifySession("/admin/courses");
  if (user.role !== "admin") {
    return (
      <section className="max-w-xl">
        <h1 className="font-serif text-3xl text-ink">Insufficient permissions</h1>
        <p className="mt-2 text-ink-soft">This part of the site is only for administrators.</p>
        <Link href="/courses" className="mt-4 inline-block text-rosewood underline">
          Back to the catalog
        </Link>
      </section>
    );
  }
  return children;
}

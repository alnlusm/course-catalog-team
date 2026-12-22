import Link from "next/link";
import { getUser, type CurrentUser } from "@/lib/dal";

async function currentUser(): Promise<CurrentUser | null> {
  try {
    return await getUser();
  } catch {
    return null;
  }
}

export default async function NavBar() {
  const user = await currentUser();
  const links = [
    { href: "/courses", label: "Courses" },
    ...(user?.studentId != null
      ? [
          { href: "/my-courses", label: "My courses" },
          { href: "/favorites", label: "Favorites" },
        ]
      : []),
    ...(user ? [{ href: "/assistant", label: "Assistant" }] : []),
    ...(user?.role === "admin" ? [{ href: "/admin/courses", label: "Admin" }] : []),
    user ? { href: "/account", label: "Account" } : { href: "/login", label: "Log in" },
  ];

  return (
    <header className="border-b border-blush-200 bg-white">
      <nav className="mx-auto flex max-w-6xl flex-wrap items-center gap-2 px-4 py-4">
        <Link href="/" className="mr-auto font-serif text-lg text-rosewood">
          Course Catalog
        </Link>
        <div className="flex flex-wrap gap-1">
          {links.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className="rounded-md px-3 py-2 text-sm text-ink-soft transition-colors hover:bg-blush-100 hover:text-rosewood"
            >
              {link.label}
            </Link>
          ))}
        </div>
      </nav>
    </header>
  );
}

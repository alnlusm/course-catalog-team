import Link from "next/link";

const links = [
  { href: "/", label: "Home" },
  { href: "/courses", label: "Courses" },
  { href: "/filter", label: "Filter" },
  { href: "/my-courses", label: "My courses" },
  { href: "/about", label: "About" },
  { href: "/account", label: "Account" },
];

export default function NavBar() {
  return (
    <header className="border-b border-blush-200 bg-white">
      <nav className="mx-auto flex max-w-6xl flex-wrap items-center gap-4 px-4 py-4">
        <Link href="/" className="mr-auto font-serif text-lg text-rosewood">
          Course Catalog
        </Link>
        <div className="flex gap-1">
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

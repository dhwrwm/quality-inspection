"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

export function MainNav({ canLogInspections }: { canLogInspections: boolean }) {
  const pathname = usePathname();
  const onNewInspection = pathname === "/inspections/new";
  const links = [
    ...(canLogInspections
      ? [{ href: "/inspections/new", label: "New inspection", active: onNewInspection }]
      : []),
    {
      href: "/inspections",
      label: "Inspections",
      active: pathname.startsWith("/inspections") && !onNewInspection,
    },
    { href: "/dashboard", label: "Dashboard", active: pathname === "/dashboard" },
  ];

  return (
    <nav aria-label="Main" className="-mx-2 flex grow basis-full flex-wrap sm:mx-0 sm:basis-0 sm:gap-2">
      {links.map(({ href, label, active }) => (
        <Link
          key={href}
          href={href}
          aria-current={active ? "page" : undefined}
          className="px-2 py-3 whitespace-nowrap sm:px-3 text-gray-300 aria-[current=page]:font-semibold aria-[current=page]:text-white aria-[current=page]:underline"
        >
          {label}
        </Link>
      ))}
    </nav>
  );
}

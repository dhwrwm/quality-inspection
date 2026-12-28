import Link from "next/link";

import { buttonVariants } from "@/components/ui/button";

import { listHref, type ListQuery, PAGE_SIZE } from "./list-query";

export function Pagination({ query, total }: { query: ListQuery; total: number }) {
  const { page } = query;
  const first = (page - 1) * PAGE_SIZE + 1;
  const last = Math.min(page * PAGE_SIZE, total);

  return (
    <nav aria-label="Pages" className="flex flex-wrap items-center justify-between gap-3">
      <span className="text-sm text-muted-foreground">
        Showing {first}–{last} of {total}
      </span>
      <div className="flex gap-3">
        {page > 1 && (
          <Link
            href={listHref({ ...query, page: page - 1 })}
            className={buttonVariants({ variant: "outline" })}
          >
            Previous
          </Link>
        )}
        {last < total && (
          <Link
            href={listHref({ ...query, page: page + 1 })}
            className={buttonVariants({ variant: "outline" })}
          >
            Next
          </Link>
        )}
      </div>
    </nav>
  );
}

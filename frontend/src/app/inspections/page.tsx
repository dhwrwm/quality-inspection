import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { DefectFilter } from "@/features/inspections/defect-filter";
import { getInspections } from "@/features/inspections/get-inspections";
import { InspectionTable } from "@/features/inspections/inspection-table";
import { listHref, parseListQuery } from "@/features/inspections/list-query";
import { Pagination } from "@/features/inspections/pagination";
import { getUserSelection } from "@/features/users/current-user";

export const metadata: Metadata = { title: "Inspections" };

type SearchParams = PageProps<"/inspections">["searchParams"];

export default function InspectionsPage({ searchParams }: PageProps<"/inspections">) {
  return (
    <main className="mx-auto flex max-w-6xl flex-col gap-6 px-6 py-8">
      <div className="flex min-h-11 flex-wrap items-center justify-between gap-4">
        <h1 className="text-3xl font-bold">Inspections</h1>
        <Suspense>
          <Filter searchParams={searchParams} />
        </Suspense>
      </div>
      <Suspense fallback={<p role="status">Loading…</p>}>
        <Results searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

async function Filter({ searchParams }: { searchParams: SearchParams }) {
  return <DefectFilter defectType={parseListQuery(await searchParams).defectType} />;
}

async function Results({ searchParams }: { searchParams: SearchParams }) {
  const query = parseListQuery(await searchParams);
  const { currentUser } = await getUserSelection();
  const { items, total } = await getInspections(currentUser.id, query);

  if (items.length === 0) {
    return (
      <div className="rounded-lg border bg-card p-6 text-muted-foreground">
        {total > 0 ? (
          <>
            There is nothing on this page.{" "}
            <Link href={listHref({ ...query, page: 1 })} className="text-primary underline">
              Go to the first page
            </Link>
          </>
        ) : query.defectType ? (
          `No inspections with the result “${query.defectType}”.`
        ) : (
          "No inspections yet."
        )}
      </div>
    );
  }
  return (
    <>
      <InspectionTable inspections={items} />
      <Pagination query={query} total={total} />
    </>
  );
}

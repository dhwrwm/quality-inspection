import type { Metadata } from "next";
import { Suspense } from "react";

import { getBatches } from "@/features/batches/get-batches";
import { BatchFilter } from "@/features/dashboard/batch-filter";
import { DashboardFigures } from "@/features/dashboard/dashboard-figures";
import { getDashboard } from "@/features/dashboard/get-dashboard";
import { getUserSelection } from "@/features/users/current-user";

export const metadata: Metadata = { title: "Dashboard" };

export default function DashboardPage({ searchParams }: PageProps<"/dashboard">) {
  return (
    <main className="mx-auto flex max-w-6xl flex-col gap-6 px-6 py-8">
      <h1 className="text-3xl font-bold">Dashboard</h1>
      <Suspense fallback={<p role="status">Loading…</p>}>
        <DashboardContent searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

async function DashboardContent({ searchParams }: Pick<PageProps<"/dashboard">, "searchParams">) {
  const { batch_id } = await searchParams;
  const { currentUser } = await getUserSelection();
  const batches = await getBatches(currentUser.id);
  // Anyone can edit the address, so an unknown batch shows all of them.
  const batchId = batches.find((batch) => batch.id === batch_id)?.id ?? null;
  const dashboard = await getDashboard(currentUser.id, batchId);

  return (
    <>
      <BatchFilter batches={batches} batchId={batchId} />
      <DashboardFigures dashboard={dashboard} scope={batchId ?? "All batches"} />
    </>
  );
}

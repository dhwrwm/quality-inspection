import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { getBatches } from "@/features/batches/get-batches";
import { NewInspection } from "@/features/inspections/new-inspection";
import { getUserSelection, isEngineer } from "@/features/users/current-user";

export const metadata: Metadata = { title: "New inspection" };

export default function NewInspectionPage() {
  return (
    <main className="mx-auto max-w-5xl px-6 py-8">
      <Suspense fallback={<p role="status">Loading…</p>}>
        <InspectionEntry />
      </Suspense>
    </main>
  );
}

async function InspectionEntry() {
  const { currentUser } = await getUserSelection();
  if (!isEngineer(currentUser)) {
    return (
      <div className="mx-auto max-w-3xl rounded-lg border bg-card p-6">
        <h1 className="mb-2 text-xl font-bold">Read-only access</h1>
        <p className="mb-3">Production Supervisors can&apos;t log inspections.</p>
        <Link href="/inspections" className="text-primary underline">
          View inspections
        </Link>
      </div>
    );
  }
  return <NewInspection batches={await getBatches(currentUser.id)} />;
}

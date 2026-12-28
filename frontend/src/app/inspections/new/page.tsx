import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { getUserSelection, isEngineer } from "@/features/users/current-user";

export const metadata: Metadata = { title: "New inspection" };

export default function NewInspectionPage() {
  return (
    <main className="mx-auto max-w-3xl px-6 py-10">
      <Suspense fallback={<p role="status">Loading…</p>}>
        <NewInspection />
      </Suspense>
    </main>
  );
}

async function NewInspection() {
  const { currentUser } = await getUserSelection();
  if (!isEngineer(currentUser)) {
    return (
      <div className="rounded-lg border border-gray-200 bg-white p-6">
        <h1 className="mb-2 text-xl font-bold">Read-only access</h1>
        <p className="mb-3">Production Supervisors can&apos;t log inspections.</p>
        <Link href="/inspections" className="text-blue-700 underline">
          View inspections
        </Link>
      </div>
    );
  }
  return <h1 className="text-3xl font-bold">New inspection</h1>;
}

import Link from "next/link";

export default function InspectionNotFound() {
  return (
    <main className="mx-auto max-w-3xl px-6 py-10">
      <div className="rounded-lg border bg-card p-6">
        <h1 className="mb-2 text-xl font-bold">Inspection not found</h1>
        <Link href="/inspections" className="text-primary underline">
          View inspections
        </Link>
      </div>
    </main>
  );
}

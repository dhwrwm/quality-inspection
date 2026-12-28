"use client";

import { Button } from "@/components/ui/button";

export default function ErrorPage({ retry }: { error: unknown; retry: () => void }) {
  return (
    <main className="mx-auto max-w-3xl px-6 py-10">
      <div role="alert" className="rounded-lg border bg-card p-6">
        <h1 className="mb-2 text-xl font-bold">Something went wrong</h1>
        <p className="mb-4">The page could not be loaded. Check that the API is running.</p>
        <Button onClick={retry}>Try again</Button>
      </div>
    </main>
  );
}

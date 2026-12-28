"use client";

export default function ErrorPage({ retry }: { error: unknown; retry: () => void }) {
  return (
    <main className="mx-auto max-w-3xl px-6 py-10">
      <div role="alert" className="rounded-lg border border-gray-200 bg-white p-6">
        <h1 className="mb-2 text-xl font-bold">Something went wrong</h1>
        <p className="mb-4">The page could not be loaded. Check that the API is running.</p>
        <button
          type="button"
          onClick={retry}
          className="min-h-11 cursor-pointer rounded-md bg-blue-700 px-4 font-semibold text-white"
        >
          Try again
        </button>
      </div>
    </main>
  );
}

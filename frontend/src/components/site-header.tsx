import { connection } from "next/server";
import { Suspense } from "react";

import { getUserSelection, isEngineer } from "@/features/users/current-user";
import { UserSwitcher } from "@/features/users/user-switcher";

import { MainNav } from "./main-nav";

export function SiteHeader() {
  return (
    <header className="flex min-h-19.5 flex-wrap items-center gap-x-8 gap-y-2 bg-gray-900 px-4 py-3 text-white sm:px-8">
      <div className="font-bold">Quality Inspection</div>
      <Suspense>
        <HeaderControls />
      </Suspense>
    </header>
  );
}

async function HeaderControls() {
  // Wait for a real request, so that the catch below only sees API failures and not the signal
  // Next.js uses to stop prerendering.
  await connection();

  // error.tsx only covers pages, so the header has to survive an API failure itself.
  const selection = await getUserSelection().catch((error: unknown) => {
    console.error(error);
    return null;
  });
  if (!selection) {
    return <MainNav canLogInspections={false} />;
  }
  return (
    <>
      <MainNav canLogInspections={isEngineer(selection.currentUser)} />
      <UserSwitcher {...selection} />
    </>
  );
}

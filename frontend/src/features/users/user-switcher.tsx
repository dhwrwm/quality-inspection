"use client";

import { useTransition } from "react";

import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";

import { switchUser } from "./actions";
import type { User } from "./current-user";

const ROLE_LABELS = { QUALITY_ENGINEER: "Engineer", PRODUCTION_SUPERVISOR: "Supervisor" };

export function UserSwitcher({ users, currentUser }: { users: User[]; currentUser: User }) {
  const [isPending, startTransition] = useTransition();
  const engineersFirst = users.toSorted((a, b) => b.role.localeCompare(a.role));

  return (
    <div className="flex flex-wrap items-center gap-3">
      <span className="text-sm text-gray-300">{currentUser.name}</span>
      <ToggleGroup
        aria-label="Demo role"
        className="rounded-lg border border-gray-600 p-1"
        spacing={1}
        disabled={isPending}
        value={[currentUser.id]}
        onValueChange={([userId]) => {
          // Pressing the selected role again would clear it, which means nothing here.
          if (userId) startTransition(() => switchUser(userId));
        }}
      >
        {engineersFirst.map((user) => (
          <ToggleGroupItem
            key={user.id}
            value={user.id}
            className="rounded-md font-semibold text-gray-300 hover:bg-gray-800 hover:text-white aria-pressed:bg-white aria-pressed:text-gray-900"
          >
            {ROLE_LABELS[user.role]}
          </ToggleGroupItem>
        ))}
      </ToggleGroup>
    </div>
  );
}

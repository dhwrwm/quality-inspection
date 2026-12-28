import "server-only";

import { getJson } from "@/lib/api";

import type { Dashboard } from "./dashboard-figures";

export function getDashboard(userId: string, batchId: string | null) {
  const query = batchId ? `?${new URLSearchParams({ batch_id: batchId })}` : "";
  return getJson<Dashboard>(`/dashboard${query}`, userId);
}

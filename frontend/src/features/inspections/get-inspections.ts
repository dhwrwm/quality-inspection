import "server-only";

import { ApiError, getJson } from "@/lib/api";

import { type ListQuery, PAGE_SIZE } from "./list-query";
import type { Inspection, InspectionDetail } from "./types";

export function getInspections(userId: string, { defectType, page }: ListQuery) {
  const params = new URLSearchParams({
    limit: String(PAGE_SIZE),
    offset: String((page - 1) * PAGE_SIZE),
  });
  if (defectType) params.set("defect_type", defectType);
  return getJson<{ items: Inspection[]; total: number }>(`/inspections?${params}`, userId);
}

/** Returns null when there is no such inspection, or when the ID is not a valid one (422). */
export async function getInspection(userId: string, id: string) {
  try {
    return await getJson<InspectionDetail>(`/inspections/${encodeURIComponent(id)}`, userId);
  } catch (error) {
    if (error instanceof ApiError && [404, 422].includes(error.status)) return null;
    throw error;
  }
}

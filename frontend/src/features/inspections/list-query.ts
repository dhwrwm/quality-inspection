import { DEFECT_TYPES, type DefectType } from "./types";

export const PAGE_SIZE = 20;

export type ListQuery = { defectType: DefectType | null; page: number };

type SearchParams = Record<string, string | string[] | undefined>;

/** Read the filter and page from the address. Anyone can edit it, so odd values are ignored. */
export function parseListQuery({ defect_type, page }: SearchParams): ListQuery {
  return {
    defectType: DEFECT_TYPES.find((defectType) => defectType === defect_type) ?? null,
    // At most four digits, which keeps the offset within the API's limit.
    page: typeof page === "string" && /^[1-9]\d{0,3}$/.test(page) ? Number(page) : 1,
  };
}

/** The address of a page of the list. */
export function listHref({ defectType, page }: ListQuery): string {
  const params = new URLSearchParams();
  if (defectType) params.set("defect_type", defectType);
  if (page > 1) params.set("page", String(page));
  return params.size ? `/inspections?${params}` : "/inspections";
}

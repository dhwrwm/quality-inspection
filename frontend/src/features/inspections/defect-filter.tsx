"use client";

import { FilterSelect } from "@/components/filter-select";

import { listHref } from "./list-query";
import { DEFECT_TYPES, type DefectType } from "./types";

export function DefectFilter({ defectType }: { defectType: DefectType | null }) {
  return (
    <FilterSelect
      label="Defect type"
      allLabel="All defect types"
      options={DEFECT_TYPES.map((option) => ({ value: option, label: option }))}
      value={defectType}
      hrefFor={(selected) => listHref({ defectType: selected, page: 1 })}
      className="w-52"
    />
  );
}

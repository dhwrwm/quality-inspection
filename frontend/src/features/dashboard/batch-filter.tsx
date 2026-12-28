"use client";

import { FilterSelect } from "@/components/filter-select";
import { type Batch, batchLabel } from "@/features/batches/types";

export function BatchFilter({ batches, batchId }: { batches: Batch[]; batchId: string | null }) {
  return (
    <FilterSelect
      label="Batch"
      allLabel="All batches"
      options={batches.map((batch) => ({ value: batch.id, label: batchLabel(batch) }))}
      value={batchId}
      hrefFor={(selected) =>
        selected ? `/dashboard?${new URLSearchParams({ batch_id: selected })}` : "/dashboard"
      }
      className="w-md"
    />
  );
}

export type Batch = { id: string; product_name: string; production_line: string };

export const batchLabel = (batch: Batch) =>
  `${batch.id} · ${batch.product_name} · ${batch.production_line}`;

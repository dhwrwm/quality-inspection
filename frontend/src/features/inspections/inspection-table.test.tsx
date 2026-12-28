import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { InspectionTable } from "./inspection-table";
import type { Inspection } from "./types";

afterEach(cleanup);

const inspection: Inspection = {
  id: "inspection-1",
  ai_analysis_id: "analysis-1",
  batch_id: "BATCH-001",
  ai_predicted_defect_type: "Dent",
  ai_confidence: 0.83,
  final_defect_type: "Dent",
  was_overridden: false,
  comments: null,
  inspector: "Priya Singh",
  inspected_at: "2026-12-28T11:42:00Z",
};

test.each([
  [false, "Accepted"],
  [true, "Overridden"],
  [null, "Manual"],
])("shows was_overridden %s as %s", (was_overridden, label) => {
  render(<InspectionTable inspections={[{ ...inspection, was_overridden }]} />);

  const row = within(screen.getAllByRole("row")[1]);
  row.getByText(label);
  row.getByText("Priya Singh");
  expect(row.getByRole("link", { name: "Dent" }).getAttribute("href")).toBe(
    "/inspections/inspection-1",
  );
});

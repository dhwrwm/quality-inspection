import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { type Dashboard, DashboardFigures } from "./dashboard-figures";

afterEach(cleanup);

// The worked example from the assignment.
const example: Dashboard = {
  total_inspected: 10,
  passed: 6,
  rejected: 4,
  defect_rate: 40,
  ai_accepted: 8,
  ai_predictions: 10,
  ai_acceptance_rate: 80,
  defect_breakdown: { Scratch: 1, Dent: 2, "Paint Issue": 1, "Missing Component": 0 },
};

/** The text shown for a label, such as "40%4 of 10". */
const shown = (label: string) => screen.getByText(label).nextElementSibling?.textContent;

test("shows the assignment's worked example", () => {
  render(<DashboardFigures dashboard={example} scope="All batches" />);

  expect(shown("Total inspected")).toBe("10All batches");
  expect(shown("Passed")).toBe("6No Defect");
  expect(shown("Rejected")).toBe("4Any defect");
  expect(shown("Defect rate")).toBe("40%4 of 10");
  expect(shown("AI acceptance rate")).toBe("80%8 of 10 with a prediction");
  expect(shown("Scratch")).toBe("1");
  expect(shown("Dent")).toBe("2");
  expect(shown("Paint Issue")).toBe("1");
  expect(shown("Missing Component")).toBe("0");
});

test("does not show a rate of 0% when there is nothing to measure", () => {
  const empty: Dashboard = {
    total_inspected: 0,
    passed: 0,
    rejected: 0,
    defect_rate: null,
    ai_accepted: 0,
    ai_predictions: 0,
    ai_acceptance_rate: null,
    defect_breakdown: { Scratch: 0, Dent: 0, "Paint Issue": 0, "Missing Component": 0 },
  };
  render(<DashboardFigures dashboard={empty} scope="BATCH-002" />);

  expect(shown("Defect rate")).toBe("–No inspections yet");
  expect(shown("AI acceptance rate")).toBe("–No AI predictions yet");
});

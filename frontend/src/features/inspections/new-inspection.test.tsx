import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { Activity } from "react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { analysePhoto, submitInspection } from "./actions";
import { NewInspection } from "./new-inspection";
import type { Prediction } from "./types";

vi.mock("./actions", () => ({ analysePhoto: vi.fn(), submitInspection: vi.fn() }));

const BATCHES = [{ id: "BATCH-001", product_name: "Steel Bracket", production_line: "Line 3" }];
const DENT: Prediction = { defectType: "Dent", confidence: 0.83 };

beforeEach(() => {
  vi.mocked(submitInspection).mockReset();
  vi.mocked(submitInspection).mockResolvedValue({ ok: true, data: { inspectionId: "inspection-1" } });
  vi.mocked(analysePhoto).mockReset();
  // jsdom does not implement these.
  URL.createObjectURL = () => "blob:photo";
  URL.revokeObjectURL = () => {};
});

afterEach(cleanup);

const button = (name: string) => screen.getByRole<HTMLButtonElement>("button", { name });
const click = (name: string) => fireEvent.click(button(name));
const choose = (name: RegExp) => fireEvent.click(screen.getByRole("radio", { name }));

function upload(photo: File) {
  fireEvent.change(screen.getByLabelText("Choose a photo of the unit"), {
    target: { files: [photo] },
  });
  click("Upload and analyse");
}

/** Upload a photo and go to the decision, which comes straight away when the AI failed. */
async function reachDecision(prediction: Prediction | null) {
  const failureReason = prediction ? null : "The AI took too long to answer";
  vi.mocked(analysePhoto).mockResolvedValue({
    ok: true,
    data: { id: "analysis-1", prediction, failureReason },
  });
  upload(new File(["photo"], "unit.png", { type: "image/png" }));
  if (prediction) {
    fireEvent.click(await screen.findByRole("button", { name: "Review and decide" }));
  }
  await screen.findByText("Your classification");
}

test("accepts the AI's prediction, which is preselected", async () => {
  render(<NewInspection batches={BATCHES} />);
  await reachDecision(DENT);
  screen.getByText("83% confidence");

  click("Accept and submit");

  await screen.findByText("Inspection saved");
  const link = screen.getByRole("link", { name: "View this inspection" });
  expect(link.getAttribute("href")).toBe("/inspections/inspection-1");
  expect(submitInspection).toHaveBeenCalledExactlyOnceWith({
    analysisId: "analysis-1",
    batchId: "BATCH-001",
    defectType: "Dent",
    comments: "",
  });
});

test("overrides the prediction, with a comment", async () => {
  render(<NewInspection batches={BATCHES} />);
  await reachDecision(DENT);

  choose(/No Defect/);
  fireEvent.change(screen.getByLabelText("Comments (optional)"), { target: { value: "Shadow" } });
  click("Submit override");

  await screen.findByText("Inspection saved");
  expect(submitInspection).toHaveBeenCalledExactlyOnceWith(
    expect.objectContaining({ defectType: "No Defect", comments: "Shadow" }),
  );
});

test("requires a manual classification when the AI failed", async () => {
  render(<NewInspection batches={BATCHES} />);
  await reachDecision(null);
  screen.getByText("AI analysis failed.");
  screen.getByText("The AI took too long to answer.");
  expect(button("Choose a classification").disabled).toBe(true);

  choose(/Scratch/);
  click("Save manual classification");

  await screen.findByText("Inspection saved");
});

test("shows a prediction that has no confidence value", async () => {
  render(<NewInspection batches={BATCHES} />);
  await reachDecision({ defectType: "Dent", confidence: null });

  screen.getByText("Confidence unknown");
  expect(screen.queryByText("AI analysis failed.")).toBeNull();
});

test.each([
  ["the wrong type", new File(["text"], "notes.txt", { type: "text/plain" }), /JPEG, PNG or WebP image/],
  [
    "over 10 MB",
    new File([new Uint8Array(10 * 1024 * 1024 + 1)], "big.png", { type: "image/png" }),
    /at most 10 MB/,
  ],
])("does not upload a file that is %s", (_name, file, message) => {
  render(<NewInspection batches={BATCHES} />);

  upload(file);

  expect(screen.getByRole("alert").textContent).toMatch(message);
  expect(analysePhoto).not.toHaveBeenCalled();
});

test("returns to the upload form when the upload is refused", async () => {
  vi.mocked(analysePhoto).mockResolvedValue({ ok: false, message: "Not an image" });
  render(<NewInspection batches={BATCHES} />);

  upload(new File(["fake"], "fake.png", { type: "image/png" }));

  await screen.findByText("Not an image");
  expect(button("Upload and analyse").disabled).toBe(false);
});

test("cannot be abandoned while it is being saved", async () => {
  let finishSaving = () => {};
  vi.mocked(submitInspection).mockReturnValue(
    new Promise((resolve) => {
      finishSaving = () => resolve({ ok: true, data: { inspectionId: "inspection-1" } });
    }),
  );
  render(<NewInspection batches={BATCHES} />);
  await reachDecision(DENT);

  click("Accept and submit");

  await screen.findByRole("button", { name: "Saving…" });
  expect(button("Choose another photo").disabled).toBe(true);
  finishSaving();
  await screen.findByText("Inspection saved");
});

test("can be retried after a lost answer, without claiming what was saved", async () => {
  vi.mocked(submitInspection).mockRejectedValueOnce(new Error("connection lost"));
  render(<NewInspection batches={BATCHES} />);
  await reachDecision(DENT);
  click("Accept and submit");
  await screen.findByText(/couldn't confirm that the inspection was saved/);
  // The error can appear just before the form is enabled again.
  await screen.findByRole("button", { name: "Accept and submit" });

  vi.mocked(submitInspection).mockResolvedValue({ ok: true, data: { inspectionId: null } });
  choose(/Scratch/);
  click("Submit override");

  await screen.findByText("This inspection was already saved");
  expect(screen.queryByText("Scratch")).toBeNull();
});

/** Next.js hides a page with Activity instead of removing it when the user goes elsewhere. */
const page = (mode: "visible" | "hidden") => (
  <Activity mode={mode}>
    <NewInspection batches={BATCHES} />
  </Activity>
);

test("starts afresh when the user returns after saving", async () => {
  const { rerender } = render(page("visible"));
  await reachDecision(DENT);
  click("Accept and submit");
  await screen.findByText("Inspection saved");

  rerender(page("hidden"));
  rerender(page("visible"));

  expect(screen.queryByText("Inspection saved")).toBeNull();
  button("Upload and analyse");
});

test("keeps an unfinished review when the user returns", async () => {
  const { rerender } = render(page("visible"));
  await reachDecision(DENT);
  choose(/Scratch/);

  rerender(page("hidden"));
  rerender(page("visible"));

  button("Submit override");
});

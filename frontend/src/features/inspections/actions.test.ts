// @vitest-environment node
import { revalidatePath } from "next/cache";
import { beforeEach, expect, test, vi } from "vitest";

import { analysePhoto, submitInspection } from "./actions";
import type { Decision } from "./types";

vi.mock("next/cache", () => ({ revalidatePath: vi.fn() }));
vi.mock("@/features/users/current-user", () => ({
  getUserSelection: async () => ({ currentUser: { id: "engineer-1" } }),
}));

const fetchMock = vi.fn<typeof fetch>();

beforeEach(() => {
  fetchMock.mockReset();
  vi.mocked(revalidatePath).mockReset();
  vi.stubGlobal("fetch", fetchMock);
  // Failures are logged on the server, which would only clutter the test output.
  vi.spyOn(console, "error").mockImplementation(() => {});
});

const decision: Decision = {
  analysisId: "analysis-1",
  batchId: "BATCH-001",
  defectType: "Paint Issue",
  comments: "  Discoloration  ",
};

function photoForm() {
  const formData = new FormData();
  formData.set("image", new File(["photo"], "unit.png", { type: "image/png" }));
  return formData;
}

test("submits the decision as the current user", async () => {
  fetchMock.mockResolvedValue(Response.json({ id: "inspection-1" }, { status: 201 }));

  expect(await submitInspection(decision)).toEqual({ ok: true, data: { inspectionId: "inspection-1" } });
  expect(revalidatePath).toHaveBeenCalledWith("/inspections");

  const [url, init] = fetchMock.mock.calls[0];
  expect(url).toMatch(/\/inspections$/);
  expect(new Headers(init?.headers).get("X-User-Id")).toBe("engineer-1");
  // The API derives the inspector and the override status, so neither is sent.
  expect(JSON.parse(String(init?.body))).toEqual({
    ai_analysis_id: "analysis-1",
    batch_id: "BATCH-001",
    final_defect_type: "Paint Issue",
    comments: "Discoloration",
  });
});

test("treats a conflict as an inspection that was already saved", async () => {
  fetchMock.mockResolvedValue(Response.json({ detail: "Conflict" }, { status: 409 }));

  expect(await submitInspection(decision)).toEqual({ ok: true, data: { inspectionId: null } });
  expect(revalidatePath).toHaveBeenCalledWith("/inspections");
});

test("returns the API's explanation when it refuses a submission", async () => {
  const detail = "Only Quality Engineers can do this";
  fetchMock.mockResolvedValue(Response.json({ detail }, { status: 403 }));

  expect(await submitInspection(decision)).toEqual({ ok: false, message: detail });
});

test("gives no explanation when the outcome is unknown", async () => {
  fetchMock.mockRejectedValue(new TypeError("fetch failed"));

  expect(await submitInspection(decision)).toEqual({ ok: false, message: undefined });
});

test.each([
  ["a prediction", "Dent", 0.83, null, { defectType: "Dent", confidence: 0.83 }],
  ["a prediction without confidence", "Dent", null, null, { defectType: "Dent", confidence: null }],
  ["a failed analysis", null, null, "The AI took too long to answer", null],
])("reads %s", async (_name, predicted_defect_type, confidence, error_message, prediction) => {
  fetchMock.mockResolvedValue(
    Response.json(
      { id: "analysis-1", predicted_defect_type, confidence, error_message },
      { status: 201 },
    ),
  );

  expect(await analysePhoto(photoForm())).toEqual({
    ok: true,
    data: { id: "analysis-1", prediction, failureReason: error_message },
  });
});

test("does not call the API without a photo", async () => {
  expect((await analysePhoto(new FormData())).ok).toBe(false);
  expect(fetchMock).not.toHaveBeenCalled();
});

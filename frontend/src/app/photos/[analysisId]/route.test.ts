// @vitest-environment node
import { beforeEach, expect, test, vi } from "vitest";

import { GET } from "./route";

const ID = "11111111-1111-4111-8111-111111111111";
const fetchMock = vi.fn<typeof fetch>();

beforeEach(() => {
  fetchMock.mockReset();
  vi.stubGlobal("fetch", fetchMock);
});

const getPhoto = (analysisId: string) =>
  GET(new Request("http://test"), { params: Promise.resolve({ analysisId }) });

test("forwards the photo with its type", async () => {
  fetchMock.mockResolvedValue(new Response("photo", { headers: { "Content-Type": "image/png" } }));

  const response = await getPhoto(ID);

  expect(await response.text()).toBe("photo");
  expect(response.headers.get("Content-Type")).toBe("image/png");
});

test.each(["..", "../inspections", "not-an-id"])("never asks the API for %s", async (id) => {
  expect((await getPhoto(id)).status).toBe(404);
  expect(fetchMock).not.toHaveBeenCalled();
});

test("does not cache a missing photo or an unreachable API", async () => {
  fetchMock.mockResolvedValueOnce(new Response(null, { status: 404 }));
  const missing = await getPhoto(ID);
  expect(missing.status).toBe(404);
  expect(missing.headers.has("Cache-Control")).toBe(false);

  fetchMock.mockRejectedValueOnce(new TypeError("fetch failed"));
  expect((await getPhoto(ID)).status).toBe(502);
});

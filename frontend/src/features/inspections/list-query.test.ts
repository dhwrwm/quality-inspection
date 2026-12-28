import { expect, test } from "vitest";

import { listHref, parseListQuery } from "./list-query";

test("the filter and page survive a round trip through the address", () => {
  const query = { defectType: "Paint Issue", page: 3 } as const;
  const { searchParams } = new URL(listHref(query), "http://test");

  expect(parseListQuery(Object.fromEntries(searchParams))).toEqual(query);
});

test("the first unfiltered page has a plain address", () => {
  expect(listHref({ defectType: null, page: 1 })).toBe("/inspections");
});

test.each([
  {},
  { defect_type: "Rust", page: "0" },
  { defect_type: ["Dent", "Scratch"], page: ["1", "2"] },
  { page: "-1" },
  { page: "1.5" },
  { page: "99999999999" },
])("ignores missing or invalid values: %j", (searchParams) => {
  expect(parseListQuery(searchParams)).toEqual({ defectType: null, page: 1 });
});

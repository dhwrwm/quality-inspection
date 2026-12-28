import "server-only";

import { getJson } from "@/lib/api";

import type { Batch } from "./types";

export const getBatches = (userId: string) => getJson<Batch[]>("/batches", userId);

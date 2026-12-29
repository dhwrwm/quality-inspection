"use server";

import { revalidatePath } from "next/cache";

import { getUserSelection } from "@/features/users/current-user";
import { ApiError, postForm, postJson } from "@/lib/api";

import type { ActionResult, Analysis, Decision, DefectType } from "./types";

// Anyone can call a Server Action directly. The API checks the role and validates every field, so
// these only pass the request on.

type AnalysisResponse = {
  id: string;
  predicted_defect_type: DefectType | null;
  confidence: number | null;
  error_message: string | null;
};

export async function analysePhoto(formData: FormData): Promise<ActionResult<Analysis>> {
  const image = formData.get("image");
  if (!(image instanceof File)) return { ok: false, message: "Choose a photo first." };

  const body = new FormData();
  body.set("image", image);
  return withMessage(async () => {
    const { currentUser } = await getUserSelection();
    const analysis = await postForm<AnalysisResponse>("/analyses", currentUser.id, body);
    const { predicted_defect_type: defectType, confidence } = analysis;
    return {
      id: analysis.id,
      prediction: defectType ? { defectType, confidence } : null,
      failureReason: analysis.error_message,
    };
  });
}

/** Returns the new inspection's ID, or null when an earlier attempt was already saved. */
export async function submitInspection(
  decision: Decision,
): Promise<ActionResult<{ inspectionId: string | null }>> {
  return withMessage(async () => {
    const { currentUser } = await getUserSelection();
    try {
      const { id } = await postJson<{ id: string }>("/inspections", currentUser.id, {
        ai_analysis_id: decision.analysisId,
        batch_id: decision.batchId,
        final_defect_type: decision.defectType,
        comments: decision.comments.trim() || null,
      });
      refreshLists();
      return { inspectionId: id };
    } catch (error) {
      // An earlier attempt was saved, but its answer never arrived. The API also returns 409 for a
      // pending analysis, but those never reach the form.
      if (error instanceof ApiError && error.status === 409) {
        refreshLists();
        return { inspectionId: null };
      }
      throw error;
    }
  });
}

/** Make the browser drop the pages it remembers, or its Back button would show an old list. */
function refreshLists() {
  revalidatePath("/inspections");
  revalidatePath("/dashboard");
}

/** Return the API's explanation, because errors thrown here reach the browser without one. */
async function withMessage<T>(action: () => Promise<T>): Promise<ActionResult<T>> {
  try {
    return { ok: true, data: await action() };
  } catch (error) {
    console.error(error);
    return { ok: false, message: error instanceof ApiError ? error.detail : undefined };
  }
}

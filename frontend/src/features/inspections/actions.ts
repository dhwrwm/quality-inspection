"use server";

import { getUserSelection } from "@/features/users/current-user";
import { ApiError, postForm, postJson } from "@/lib/api";

import type { ActionResult, Analysis, Decision, DefectType } from "./types";

// Anyone can call a Server Action directly. The API checks the role and validates every field, so
// these only pass the request on.

type AnalysisResponse = {
  id: string;
  predicted_defect_type: DefectType | null;
  confidence: number | null;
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
    };
  });
}

export async function submitInspection(
  decision: Decision,
): Promise<ActionResult<{ alreadySaved: boolean }>> {
  return withMessage(async () => {
    const { currentUser } = await getUserSelection();
    try {
      await postJson("/inspections", currentUser.id, {
        ai_analysis_id: decision.analysisId,
        batch_id: decision.batchId,
        final_defect_type: decision.defectType,
        comments: decision.comments.trim() || null,
      });
      return { alreadySaved: false };
    } catch (error) {
      // An earlier attempt was saved, but its answer never arrived. The API also returns 409 for a
      // pending analysis, but those never reach the form.
      if (error instanceof ApiError && error.status === 409) return { alreadySaved: true };
      throw error;
    }
  });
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

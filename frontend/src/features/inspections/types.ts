export const DEFECT_TYPES = [
  "Scratch",
  "Dent",
  "Paint Issue",
  "Missing Component",
  "No Defect",
] as const;

export type DefectType = (typeof DEFECT_TYPES)[number];

/** The AI can name a defect without saying how confident it is. */
export type Prediction = { defectType: DefectType; confidence: number | null };

export const confidenceLabel = (confidence: number | null) =>
  confidence === null ? null : `${Math.round(confidence * 100)}%`;

/** `prediction` is null when the AI failed, and the engineer classifies the photo manually. */
export type Analysis = { id: string; prediction: Prediction | null };

export type Decision = {
  analysisId: string;
  batchId: string;
  defectType: DefectType;
  comments: string;
};

/** `message` is the API's explanation. It is missing when the outcome is unknown. */
export type ActionResult<T> = { ok: true; data: T } | { ok: false; message?: string };

/** An inspection as the API returns it. */
export type Inspection = {
  id: string;
  ai_analysis_id: string;
  batch_id: string;
  ai_predicted_defect_type: DefectType | null;
  ai_confidence: number | null;
  final_defect_type: DefectType;
  /** Null when the AI failed, so there was nothing to accept or override. */
  was_overridden: boolean | null;
  comments: string | null;
  inspector: string;
  inspected_at: string;
};

export type InspectionDetail = Inspection & { ai_provider: string; ai_model: string };

/** Served by app/photos, which gets the photo from the API. */
export const photoUrl = (inspection: Inspection) => `/photos/${inspection.ai_analysis_id}`;

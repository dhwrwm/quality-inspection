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

import type { Prediction } from "./types";

export function PredictionSummary({ defectType, confidence }: Prediction) {
  const percentage = confidence === null ? null : `${Math.round(confidence * 100)}%`;
  return (
    <div role="status" className="flex flex-col gap-2 rounded-md bg-info p-4">
      <div className="text-sm text-gray-700">AI prediction</div>
      <div className="flex flex-wrap items-baseline justify-between gap-x-4">
        <strong className="text-2xl">{defectType}</strong>
        <span className="font-semibold">{percentage ? `${percentage} confidence` : "Confidence unknown"}</span>
      </div>
      {percentage && (
        <div aria-hidden className="h-2 rounded bg-info-track">
          <div className="h-2 rounded bg-primary" style={{ width: percentage }} />
        </div>
      )}
    </div>
  );
}

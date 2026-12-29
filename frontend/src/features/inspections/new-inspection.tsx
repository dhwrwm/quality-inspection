"use client";

import Image from "next/image";
import Link from "next/link";
import { useLayoutEffect, useState } from "react";

import { Button, buttonVariants } from "@/components/ui/button";
import { type Batch, batchLabel } from "@/features/batches/types";

import { DecisionForm } from "./decision-form";
import { PredictionSummary } from "./prediction-summary";
import type { Analysis, DefectType } from "./types";
import { UploadForm } from "./upload-form";

type Upload = { photoUrl: string; batch: Batch; analysis: Analysis | null };

type Saved = { inspectionId: string | null; defectType: DefectType };

/** Upload a photo, see the AI's prediction, then accept or override it. */
export function NewInspection({ batches }: { batches: Batch[] }) {
  // Kept here so that it survives "Log another inspection": engineers work through one batch.
  const [batchId, setBatchId] = useState<string | null>(batches[0]?.id ?? null);
  const [upload, setUpload] = useState<Upload | null>(null);
  const [isReviewing, setIsReviewing] = useState(false);
  const [saved, setSaved] = useState<Saved | null>(null);

  // Next.js keeps this page's state when the user leaves it. That suits an unfinished review, but
  // an old confirmation must not be there when they come back for the next unit.
  useLayoutEffect(() => {
    if (saved) return () => setSaved(null);
  }, [saved]);

  function startOver() {
    if (upload) URL.revokeObjectURL(upload.photoUrl);
    setUpload(null);
    setIsReviewing(false);
  }

  if (saved) {
    return (
      <div role="status" className="mx-auto flex max-w-3xl flex-col gap-4 rounded-lg border bg-card p-6">
        <h1 className="text-xl font-bold">
          {saved.inspectionId ? "Inspection saved" : "This inspection was already saved"}
        </h1>
        {saved.inspectionId ? (
          <p>
            The unit was recorded as <strong>{saved.defectType}</strong>.
          </p>
        ) : (
          <p>An earlier attempt went through. Check its classification in the inspections list.</p>
        )}
        <div className="flex flex-wrap gap-3">
          <Button onClick={() => setSaved(null)}>Log another inspection</Button>
          <Link
            href={saved.inspectionId ? `/inspections/${saved.inspectionId}` : "/inspections"}
            className={buttonVariants({ variant: "outline" })}
          >
            {saved.inspectionId ? "View this inspection" : "View inspections"}
          </Link>
        </div>
      </div>
    );
  }

  const analysis = upload?.analysis;
  // Without a prediction there is nothing to show first, so go straight to the decision.
  const showDecision = analysis && (isReviewing || !analysis.prediction);

  // The upload form stays mounted while the AI works, because it is waiting for the answer.
  return (
    <div className="flex flex-col gap-6">
      <div hidden={upload !== null} className="mx-auto w-full max-w-3xl">
        <UploadForm
          batches={batches}
          batchId={batchId}
          onBatchChange={setBatchId}
          onStart={(photo, batch) =>
            setUpload({ photoUrl: URL.createObjectURL(photo), batch, analysis: null })
          }
          onAnalysed={(result) => setUpload((current) => current && { ...current, analysis: result })}
          onFailed={startOver}
        />
      </div>
      {upload && (
        <>
          <h1 className="text-3xl font-bold">{showDecision ? "Review and submit" : "AI prediction"}</h1>
          <div className="grid items-start gap-6 md:grid-cols-2">
            <div className="flex flex-col gap-3">
              <div className="relative aspect-4/3 overflow-hidden rounded-lg bg-secondary">
                <Image src={upload.photoUrl} alt="Unit photo" fill unoptimized className="object-contain" />
              </div>
              <p className="text-sm text-muted-foreground">{batchLabel(upload.batch)}</p>
            </div>
            <section className="flex flex-col gap-5 rounded-lg border bg-card p-6">
              {!analysis && <PendingPrediction />}
              {analysis?.prediction && <PredictionSummary {...analysis.prediction} />}
              {analysis && !showDecision && (
                <>
                  <p className="text-muted-foreground">
                    Nothing is saved as an inspection until you submit your decision.
                  </p>
                  <Button onClick={() => setIsReviewing(true)}>Review and decide</Button>
                  <Button variant="outline" onClick={startOver}>
                    Choose another photo
                  </Button>
                </>
              )}
              {showDecision && (
                <DecisionForm
                  analysis={analysis}
                  batchId={upload.batch.id}
                  onSaved={(inspectionId, defectType) => {
                    startOver();
                    setSaved({ inspectionId, defectType });
                  }}
                  onChooseAnother={startOver}
                />
              )}
            </section>
          </div>
        </>
      )}
    </div>
  );
}

function PendingPrediction() {
  return (
    <div role="status" className="flex flex-col items-center gap-4 py-6 text-center">
      <div
        aria-hidden
        className="size-12 animate-spin rounded-full border-5 border-info-track border-t-primary motion-reduce:animate-none"
      />
      <strong className="text-xl">Prediction pending</strong>
      <span className="text-muted-foreground">
        Waiting for the AI response. This can take up to 30 seconds.
      </span>
    </div>
  );
}

"use client";

import { useState, useTransition } from "react";

import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { Textarea } from "@/components/ui/textarea";

import { submitInspection } from "./actions";
import { type Analysis, DEFECT_TYPES, type DefectType } from "./types";

function submitLabel(selected: DefectType | null, predicted: DefectType | undefined) {
  if (!selected) return "Choose a classification";
  if (!predicted) return "Save manual classification";
  return selected === predicted ? "Accept and submit" : "Submit override";
}

type Props = {
  analysis: Analysis;
  batchId: string;
  /** `inspectionId` is null when an earlier attempt was saved, perhaps with another choice. */
  onSaved: (inspectionId: string | null, defectType: DefectType) => void;
  onChooseAnother: () => void;
};

export function DecisionForm({ analysis, batchId, onSaved, onChooseAnother }: Props) {
  const predicted = analysis.prediction?.defectType;
  const [selected, setSelected] = useState<DefectType | null>(predicted ?? null);
  const [comments, setComments] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSaving, startSaving] = useTransition();

  function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!selected) return;
    setError(null);
    startSaving(async () => {
      const decision = { analysisId: analysis.id, batchId, defectType: selected, comments };
      // The action itself is rejected when the connection drops.
      const result = await submitInspection(decision).catch(() => null);
      if (result?.ok) {
        onSaved(result.data.inspectionId, selected);
      } else {
        setError(
          result?.message ??
            "We couldn't confirm that the inspection was saved. Try again: it won't be saved twice.",
        );
      }
    });
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-5">
      {!predicted && (
        <div role="alert" className="rounded-md bg-warning p-4 text-warning-foreground">
          <strong>AI analysis failed.</strong>
          {analysis.failureReason && <p className="text-sm">{analysis.failureReason}.</p>}
          <p className="text-sm">
            Classify the unit yourself. This inspection won&apos;t count towards AI acceptance rate.
          </p>
        </div>
      )}
      <div className="flex flex-col gap-3">
        <span id="classification" className="font-semibold">
          Your classification
        </span>
        <RadioGroup
          aria-labelledby="classification"
          value={selected}
          onValueChange={setSelected}
          disabled={isSaving}
        >
          {DEFECT_TYPES.map((defectType) => (
            <Label
              key={defectType}
              className="min-h-11 gap-3 rounded-md border border-gray-300 px-3 text-base font-normal has-data-checked:border-primary has-data-checked:bg-info"
            >
              <RadioGroupItem value={defectType} />
              <span className="flex-1">{defectType}</span>
              {defectType === predicted && (
                <span className="text-sm text-primary">AI suggested</span>
              )}
            </Label>
          ))}
        </RadioGroup>
      </div>
      <div className="flex flex-col gap-2">
        <Label htmlFor="comments" className="font-semibold">
          Comments (optional)
        </Label>
        <Textarea
          id="comments"
          rows={3}
          maxLength={2000}
          value={comments}
          onChange={(event) => setComments(event.target.value)}
          disabled={isSaving}
        />
      </div>
      {error && (
        <p role="alert" className="text-destructive">
          {error}
        </p>
      )}
      <Button type="submit" disabled={!selected || isSaving}>
        {isSaving ? "Saving…" : submitLabel(selected, predicted)}
      </Button>
      <Button variant="outline" disabled={isSaving} onClick={onChooseAnother}>
        Choose another photo
      </Button>
    </form>
  );
}

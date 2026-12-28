"use client";

import { useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { type Batch, batchLabel } from "@/features/batches/types";

import { analysePhoto } from "./actions";
import type { Analysis } from "./types";

const PHOTO_TYPES = ["image/jpeg", "image/png", "image/webp"];
const MAX_PHOTO_BYTES = 10 * 1024 * 1024;

/** The API makes the same checks. Doing them here first saves a pointless upload. */
function photoProblem(photo: File | undefined): string | null {
  if (!photo) return "Choose a photo first.";
  if (!PHOTO_TYPES.includes(photo.type)) return "The photo must be a JPEG, PNG or WebP image.";
  if (photo.size > MAX_PHOTO_BYTES) return "The photo must be at most 10 MB.";
  return null;
}

type Props = {
  batches: Batch[];
  batchId: string | null;
  onBatchChange: (batchId: string | null) => void;
  onStart: (photo: File, batch: Batch) => void;
  onAnalysed: (analysis: Analysis) => void;
  onFailed: () => void;
};

export function UploadForm({
  batches,
  batchId,
  onBatchChange,
  onStart,
  onAnalysed,
  onFailed,
}: Props) {
  const [error, setError] = useState<string | null>(null);
  const photoInput = useRef<HTMLInputElement>(null);
  const batch = batches.find(({ id }) => id === batchId);
  const items = batches.map((option) => ({ value: option.id, label: batchLabel(option) }));

  async function analyse(event: React.FormEvent) {
    event.preventDefault();
    const photo = photoInput.current?.files?.[0];
    const problem = photoProblem(photo);
    setError(problem);
    if (problem || !photo || !batch) return;

    onStart(photo, batch);
    const formData = new FormData();
    formData.set("image", photo);
    // The action itself is rejected when the connection drops.
    const result = await analysePhoto(formData).catch(() => null);
    if (result?.ok) {
      if (photoInput.current) photoInput.current.value = "";
      onAnalysed(result.data);
    } else {
      setError(result?.message ?? "The upload failed. Please try again.");
      onFailed();
    }
  }

  return (
    <form onSubmit={analyse} className="flex flex-col gap-6">
      <h1 className="text-3xl font-bold">New inspection</h1>
      <div className="flex flex-col gap-5 rounded-lg border bg-card p-6">
        <div className="flex flex-col gap-2">
          <Label htmlFor="batch" className="font-semibold">
            Batch
          </Label>
          <Select items={items} value={batchId} onValueChange={onBatchChange}>
            <SelectTrigger id="batch" className="w-full">
              <SelectValue placeholder="No batches available" />
            </SelectTrigger>
            <SelectContent>
              {items.map(({ value, label }) => (
                <SelectItem key={value} value={value}>
                  {label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        <div className="flex flex-col items-center gap-3 rounded-lg border-2 border-dashed border-input px-4 py-10 text-center">
          <Label htmlFor="photo" className="text-base font-semibold">
            Choose a photo of the unit
          </Label>
          <span id="photo-hint" className="text-sm text-muted-foreground">
            JPEG, PNG or WebP, up to 10 MB
          </span>
          <Input
            ref={photoInput}
            id="photo"
            type="file"
            accept={PHOTO_TYPES.join(",")}
            aria-describedby="photo-hint"
            className="max-w-sm"
          />
        </div>
        {error && (
          <p role="alert" className="text-destructive">
            {error}
          </p>
        )}
        <Button type="submit" disabled={!batch}>
          Upload and analyse
        </Button>
      </div>
    </form>
  );
}

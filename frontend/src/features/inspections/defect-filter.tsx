"use client";

import { useRouter } from "next/navigation";
import { useOptimistic, useTransition } from "react";

import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

import { listHref } from "./list-query";
import { DEFECT_TYPES, type DefectType } from "./types";

const ALL = "All defect types";

export function DefectFilter({ defectType }: { defectType: DefectType | null }) {
  const router = useRouter();
  const [isPending, startTransition] = useTransition();
  // Shows the choice at once. The control is not disabled meanwhile, as that would drop focus.
  const [shown, setShown] = useOptimistic(defectType);

  function filterBy(value: string | null) {
    const selected = DEFECT_TYPES.find((option) => option === value) ?? null;
    startTransition(() => {
      setShown(selected);
      router.push(listHref({ defectType: selected, page: 1 }));
    });
  }

  return (
    <div className="flex items-center gap-2">
      <Label htmlFor="defect-type" className="font-semibold">
        Defect type
      </Label>
      <Select value={shown ?? ALL} onValueChange={filterBy}>
        <SelectTrigger id="defect-type" aria-busy={isPending} className="w-52 bg-card">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          {[ALL, ...DEFECT_TYPES].map((option) => (
            <SelectItem key={option} value={option}>
              {option}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}

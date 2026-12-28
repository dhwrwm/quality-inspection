"use client";

import { useRouter } from "next/navigation";
import { useId, useOptimistic, useTransition } from "react";

import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { cn } from "@/lib/utils";

const ALL = "all";

type Props<Value extends string> = {
  label: string;
  allLabel: string;
  options: { value: Value; label: string }[];
  value: Value | null;
  /** The address that shows the given choice, where null means all. */
  hrefFor: (value: Value | null) => string;
  className?: string;
};

/** A filter that is kept in the page's address. */
export function FilterSelect<Value extends string>(props: Props<Value>) {
  const { label, allLabel, options, value, hrefFor, className } = props;
  // Next.js keeps earlier pages in the document, hidden, so a fixed ID could appear twice.
  const id = useId();
  const router = useRouter();
  const [isPending, startTransition] = useTransition();
  // Shows the choice at once. The control is not disabled meanwhile, as that would drop focus.
  const [shown, setShown] = useOptimistic(value);
  const items = [{ value: ALL, label: allLabel }, ...options];

  function filterBy(choice: string | null) {
    const selected = options.find((option) => option.value === choice)?.value ?? null;
    startTransition(() => {
      setShown(selected);
      router.push(hrefFor(selected));
    });
  }

  return (
    <div className="flex max-w-full items-center gap-2">
      <Label htmlFor={id} className="font-semibold whitespace-nowrap">
        {label}
      </Label>
      <Select items={items} value={shown ?? ALL} onValueChange={filterBy}>
        <SelectTrigger
          id={id}
          aria-busy={isPending}
          className={cn("min-w-0 bg-card", className)}
        >
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          {items.map((item) => (
            <SelectItem key={item.value} value={item.value}>
              {item.label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}

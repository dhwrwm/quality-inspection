import Image from "next/image";
import Link from "next/link";

import { LocalTime } from "@/components/local-time";

import { StatusBadge } from "./status-badge";
import { type Inspection, photoUrl } from "./types";

const COLUMNS = ["Photo", "Final defect", "AI result", "Batch", "Inspector", "Inspected"];

export function InspectionTable({ inspections }: { inspections: Inspection[] }) {
  return (
    <div className="overflow-x-auto rounded-lg border bg-card">
      <table className="w-full min-w-3xl text-left">
        <thead className="text-sm text-muted-foreground">
          <tr>
            {COLUMNS.map((column) => (
              <th key={column} scope="col" className="px-4 py-3 font-semibold">
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {inspections.map((inspection) => (
            <tr key={inspection.id} className="border-t *:px-4 *:py-3">
              <td>
                <Image
                  src={photoUrl(inspection)}
                  alt="Unit photo"
                  width={56}
                  height={42}
                  className="h-10.5 w-14 rounded bg-secondary object-cover"
                />
              </td>
              <td>
                <Link
                  href={`/inspections/${inspection.id}`}
                  className="font-semibold text-primary underline"
                >
                  {inspection.final_defect_type}
                </Link>
              </td>
              <td>
                <StatusBadge wasOverridden={inspection.was_overridden} />
              </td>
              <td>{inspection.batch_id}</td>
              <td>{inspection.inspector}</td>
              <td>
                <LocalTime value={inspection.inspected_at} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { LocalTime } from "@/components/local-time";
import { getInspection } from "@/features/inspections/get-inspections";
import { StatusBadge } from "@/features/inspections/status-badge";
import { confidenceLabel, photoUrl } from "@/features/inspections/types";
import { getUserSelection } from "@/features/users/current-user";

export const metadata: Metadata = { title: "Inspection" };

export default function InspectionPage({ params }: PageProps<"/inspections/[id]">) {
  return (
    <main className="mx-auto flex max-w-5xl flex-col gap-6 px-6 py-8">
      <Link href="/inspections" className="self-start text-primary underline">
        Back to inspections
      </Link>
      <Suspense fallback={<p role="status">Loading…</p>}>
        <InspectionDetails params={params} />
      </Suspense>
    </main>
  );
}

async function InspectionDetails({ params }: Pick<PageProps<"/inspections/[id]">, "params">) {
  const { id } = await params;
  const { currentUser } = await getUserSelection();
  const inspection = await getInspection(currentUser.id, id);
  if (!inspection) notFound();

  return (
    <>
      <div className="flex flex-wrap items-center gap-4">
        <h1 className="text-3xl font-bold">{inspection.final_defect_type}</h1>
        <StatusBadge wasOverridden={inspection.was_overridden} />
      </div>
      <div className="grid items-start gap-6 md:grid-cols-2">
        <div className="relative aspect-4/3 overflow-hidden rounded-lg bg-secondary">
          <Image
            src={photoUrl(inspection)}
            alt="Unit photo"
            fill
            sizes="(min-width: 768px) 480px, 100vw"
            className="object-contain"
          />
        </div>
        <div className="flex flex-col gap-4">
          <Section title="Human decision">
            <dl>
              <Row label="Final defect">{inspection.final_defect_type}</Row>
              <Row label="Inspector">{inspection.inspector}</Row>
              <Row label="Inspected">
                <LocalTime value={inspection.inspected_at} />
              </Row>
              <Row label="Batch">{inspection.batch_id}</Row>
            </dl>
            {inspection.comments && (
              <p className="mt-3 wrap-anywhere whitespace-pre-wrap">{inspection.comments}</p>
            )}
          </Section>
          <Section title="Original AI prediction">
            <dl>
              <Row label="Prediction">
                {inspection.ai_predicted_defect_type ?? "None, the AI analysis failed"}
              </Row>
              {inspection.ai_predicted_defect_type && (
                <Row label="Confidence">{confidenceLabel(inspection.ai_confidence) ?? "Unknown"}</Row>
              )}
              <Row label="Provider">{inspection.ai_provider}</Row>
              <Row label="Model">{inspection.ai_model}</Row>
            </dl>
          </Section>
        </div>
      </div>
    </>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="rounded-lg border bg-card p-6">
      <h2 className="mb-2 text-lg font-bold">{title}</h2>
      {children}
    </section>
  );
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex justify-between gap-4 border-b py-2">
      <dt className="text-muted-foreground">{label}</dt>
      <dd className="text-right font-semibold">{children}</dd>
    </div>
  );
}

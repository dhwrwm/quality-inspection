import type { DefectType } from "@/features/inspections/types";

/** The figures as the API calculates and rounds them. A rate is null when there is nothing to measure. */
export type Dashboard = {
  total_inspected: number;
  passed: number;
  rejected: number;
  defect_rate: number | null;
  ai_accepted: number;
  ai_predictions: number;
  ai_acceptance_rate: number | null;
  defect_breakdown: Record<Exclude<DefectType, "No Defect">, number>;
};

const percentage = (rate: number | null) => (rate === null ? "–" : `${rate}%`);

export function DashboardFigures({ dashboard, scope }: { dashboard: Dashboard; scope: string }) {
  const { total_inspected: total, rejected, ai_accepted, ai_predictions } = dashboard;
  const defects = Object.entries(dashboard.defect_breakdown);
  // The most common defect fills the whole bar. At least 1, so that no defects means empty bars.
  const longest = Math.max(1, ...defects.map(([, count]) => count));

  return (
    <>
      <dl className="grid grid-cols-[repeat(auto-fit,minmax(11.5rem,1fr))] gap-4">
        <Figure label="Total inspected" value={total} note={scope} />
        <Figure label="Passed" value={dashboard.passed} note="No Defect" />
        <Figure label="Rejected" value={rejected} note="Any defect" />
        <Figure
          label="Defect rate"
          value={percentage(dashboard.defect_rate)}
          note={total ? `${rejected} of ${total}` : "No inspections yet"}
        />
        <Figure
          label="AI acceptance rate"
          value={percentage(dashboard.ai_acceptance_rate)}
          note={
            ai_predictions
              ? `${ai_accepted} of ${ai_predictions} with a prediction`
              : "No AI predictions yet"
          }
        />
      </dl>
      <section className="flex flex-col gap-4 rounded-lg border bg-card p-6">
        <h2 className="text-lg font-bold">Defect type breakdown</h2>
        <dl className="flex flex-col gap-4">
          {defects.map(([defectType, count]) => (
            <div key={defectType} className="flex items-center gap-4">
              <dt className="w-28 shrink-0 sm:w-40">{defectType}</dt>
              <dd className="flex flex-1 items-center gap-4">
                <div aria-hidden className="h-4 flex-1 rounded bg-secondary">
                  <div
                    className="h-4 rounded bg-primary"
                    style={{ width: `${(count / longest) * 100}%` }}
                  />
                </div>
                <strong className="min-w-6 text-right">{count}</strong>
              </dd>
            </div>
          ))}
        </dl>
      </section>
    </>
  );
}

function Figure({ label, value, note }: { label: string; value: number | string; note: string }) {
  return (
    <div className="rounded-lg border bg-card p-6">
      <dt className="text-sm text-muted-foreground">{label}</dt>
      <dd>
        <div className="text-3xl font-bold">{value}</div>
        <div className="text-sm text-muted-foreground">{note}</div>
      </dd>
    </div>
  );
}

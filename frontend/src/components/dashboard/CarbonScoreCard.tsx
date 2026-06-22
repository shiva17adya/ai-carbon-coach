import { ArrowDownRight, Gauge } from "lucide-react";
import type { DashboardAnalytics } from "../../types/dashboard";
import { kg } from "../../utils/formatters";

interface CarbonScoreCardProps {
  analytics: DashboardAnalytics;
}

export function CarbonScoreCard({ analytics }: CarbonScoreCardProps) {
  const total = Number(analytics.category_breakdown.total_co2e_kg);
  const score = Math.max(0, Math.min(100, Math.round(100 - total)));
  const lastPoint = analytics.daily.points[analytics.daily.points.length - 1];
  const previousPoint = analytics.daily.points[analytics.daily.points.length - 2];
  const delta = previousPoint
    ? Number(lastPoint?.total_co2e_kg ?? 0) - Number(previousPoint.total_co2e_kg)
    : 0;

  return (
    <section className="rounded-lg border border-carbon-line bg-white p-5 shadow-panel">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-sm font-medium text-carbon-muted">Carbon score</p>
          <div className="mt-3 flex items-end gap-3">
            <span className="text-5xl font-semibold tracking-normal">{score}</span>
            <span className="pb-2 text-sm text-carbon-muted">/ 100</span>
          </div>
        </div>
        <div className="grid h-11 w-11 place-items-center rounded-md bg-[#e6f4ed] text-carbon-green">
          <Gauge size={22} aria-hidden="true" />
        </div>
      </div>

      <div className="mt-5 grid grid-cols-2 gap-3">
        <div className="rounded-md border border-carbon-line bg-carbon-canvas p-3">
          <p className="text-xs text-carbon-muted">Period total</p>
          <p className="mt-1 text-lg font-semibold">{kg(total)}</p>
        </div>
        <div className="rounded-md border border-carbon-line bg-carbon-canvas p-3">
          <p className="text-xs text-carbon-muted">Daily change</p>
          <p className="mt-1 flex items-center gap-1 text-lg font-semibold">
            <ArrowDownRight
              className={delta <= 0 ? "text-carbon-green" : "rotate-180 text-carbon-rose"}
              size={18}
              aria-hidden="true"
            />
            {kg(Math.abs(delta))}
          </p>
        </div>
      </div>
    </section>
  );
}

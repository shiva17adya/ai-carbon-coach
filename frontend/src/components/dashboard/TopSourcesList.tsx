import type { TopEmissionSource } from "../../types/dashboard";
import { kg, percent, titleCase } from "../../utils/formatters";

interface TopSourcesListProps {
  sources: TopEmissionSource[];
}

export function TopSourcesList({ sources }: TopSourcesListProps) {
  return (
    <section className="rounded-lg border border-carbon-line bg-white p-5 shadow-panel">
      <h2 className="text-base font-semibold">Top emission sources</h2>
      <div className="mt-4 space-y-4">
        {sources.map((source) => (
          <div key={source.activity_type}>
            <div className="mb-1 flex items-center justify-between gap-3">
              <span className="text-sm font-medium">{source.activity_name}</span>
              <span className="text-sm text-carbon-muted">{kg(source.total_co2e_kg)}</span>
            </div>
            <div className="h-2 rounded-full bg-[#e4ebe6]">
              <div
                className="h-2 rounded-full bg-carbon-cyan"
                style={{ width: `${Math.min(100, Number(source.percentage))}%` }}
              />
            </div>
            <div className="mt-1 flex justify-between text-xs text-carbon-muted">
              <span>{titleCase(source.category)}</span>
              <span>{percent(source.percentage)}</span>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}

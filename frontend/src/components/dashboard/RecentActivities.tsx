import { CalendarDays } from "lucide-react";
import type { ActivityLog } from "../../types/dashboard";
import { friendlyDate, kg, titleCase } from "../../utils/formatters";

interface RecentActivitiesProps {
  activities: ActivityLog[];
}

export function RecentActivities({ activities }: RecentActivitiesProps) {
  return (
    <section className="rounded-lg border border-carbon-line bg-white p-5 shadow-panel">
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-base font-semibold">Recent activities</h2>
        <CalendarDays className="text-carbon-muted" size={18} aria-hidden="true" />
      </div>
      <div className="space-y-3">
        {activities.map((activity) => (
          <div
            key={activity.id}
            className="grid grid-cols-[1fr_auto] gap-3 rounded-md border border-carbon-line bg-carbon-canvas p-3"
          >
            <div className="min-w-0">
              <p className="truncate text-sm font-medium">{titleCase(activity.activity_type)}</p>
              <p className="mt-1 text-xs text-carbon-muted">
                {friendlyDate(activity.activity_date)} · {activity.quantity} {activity.unit}
              </p>
            </div>
            <div className="text-right text-sm font-semibold">{kg(activity.co2e_kg)}</div>
          </div>
        ))}
      </div>
    </section>
  );
}

import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";
import type { FootprintPoint } from "../../types/dashboard";
import { friendlyDate, kg } from "../../utils/formatters";

interface EmissionTrendChartProps {
  points: FootprintPoint[];
}

export function EmissionTrendChart({ points }: EmissionTrendChartProps) {
  const data = points.map((point) => ({
    date: friendlyDate(point.period_start),
    total: Number(point.total_co2e_kg),
    transportation: Number(point.transportation_co2e_kg),
    food: Number(point.food_co2e_kg),
    energy: Number(point.energy_co2e_kg)
  }));

  return (
    <section className="rounded-lg border border-carbon-line bg-white p-5 shadow-panel">
      <div className="mb-4 flex items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold">Emission trend</h2>
          <p className="text-sm text-carbon-muted">Daily CO2e across recent activity</p>
        </div>
      </div>
      <div className="h-72">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ left: 0, right: 10, top: 10, bottom: 0 }}>
            <CartesianGrid stroke="#d8e1dc" strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="date" tickLine={false} axisLine={false} tick={{ fontSize: 12, fill: "#607069" }} />
            <YAxis tickLine={false} axisLine={false} tick={{ fontSize: 12, fill: "#607069" }} width={38} />
            <Tooltip
              formatter={(value: number | string) => kg(Number(value))}
              contentStyle={{
                borderRadius: 8,
                border: "1px solid #d8e1dc",
                boxShadow: "0 10px 30px rgba(39,56,47,0.08)"
              }}
            />
            <Area type="monotone" dataKey="total" stroke="#168a5b" fill="#bfe6d2" strokeWidth={2} />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}


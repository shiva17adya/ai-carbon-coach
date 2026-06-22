import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import type { CategoryBreakdownItem } from "../../types/dashboard";
import { kg, percent, titleCase } from "../../utils/formatters";

const categoryColors: Record<string, string> = {
  transportation: "#0f8fa3",
  food: "#168a5b",
  energy: "#c87a1e"
};

interface CategoryBreakdownChartProps {
  categories: CategoryBreakdownItem[];
}

export function CategoryBreakdownChart({ categories }: CategoryBreakdownChartProps) {
  const data = categories.map((item) => ({
    name: titleCase(item.category),
    value: Number(item.co2e_kg),
    percentage: Number(item.percentage),
    category: item.category
  }));

  return (
    <section className="rounded-lg border border-carbon-line bg-white p-5 shadow-panel">
      <h2 className="text-base font-semibold">Category breakdown</h2>
      <p className="text-sm text-carbon-muted">Share of total emissions</p>
      <div className="mt-4 grid gap-4 sm:grid-cols-[180px_1fr]">
        <div className="h-44">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie data={data} dataKey="value" innerRadius={48} outerRadius={78} paddingAngle={3}>
                {data.map((entry) => (
                  <Cell key={entry.category} fill={categoryColors[entry.category]} />
                ))}
              </Pie>
              <Tooltip formatter={(value: number | string) => kg(Number(value))} />
            </PieChart>
          </ResponsiveContainer>
        </div>
        <div className="space-y-3 self-center">
          {data.map((item) => (
            <div key={item.category} className="flex items-center justify-between gap-4">
              <div className="flex min-w-0 items-center gap-2">
                <span
                  className="h-3 w-3 shrink-0 rounded-sm"
                  style={{ backgroundColor: categoryColors[item.category] }}
                />
                <span className="truncate text-sm font-medium">{item.name}</span>
              </div>
              <div className="text-right text-sm">
                <div className="font-semibold">{kg(item.value)}</div>
                <div className="text-carbon-muted">{percent(item.percentage)}</div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}


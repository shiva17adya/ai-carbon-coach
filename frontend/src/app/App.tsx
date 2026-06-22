import { Activity, Bot, Gauge, Leaf, Target, UserRound } from "lucide-react";
import { DashboardPage } from "../pages/DashboardPage";

const navItems = [
  { label: "Dashboard", icon: Gauge, active: true },
  { label: "Activities", icon: Activity },
  { label: "Goals", icon: Target },
  { label: "Coach", icon: Bot },
  { label: "Profile", icon: UserRound }
];

export function App() {
  return (
    <div className="min-h-screen bg-carbon-canvas text-carbon-ink">
      <aside className="fixed inset-y-0 left-0 hidden w-64 border-r border-carbon-line bg-white lg:block">
        <div className="flex h-16 items-center gap-3 border-b border-carbon-line px-5">
          <div className="grid h-10 w-10 place-items-center rounded-md bg-carbon-green text-white">
            <Leaf size={22} aria-hidden="true" />
          </div>
          <div>
            <div className="text-sm font-semibold">AI Carbon Coach</div>
            <div className="text-xs text-carbon-muted">Personal footprint</div>
          </div>
        </div>
        <nav className="space-y-1 px-3 py-4">
          {navItems.map((item) => (
            <button
              key={item.label}
              className={`flex h-10 w-full items-center gap-3 rounded-md px-3 text-left text-sm transition ${
                item.active
                  ? "bg-carbon-green text-white"
                  : "text-carbon-muted hover:bg-[#eef4f0] hover:text-carbon-ink"
              }`}
              type="button"
            >
              <item.icon size={18} aria-hidden="true" />
              <span>{item.label}</span>
            </button>
          ))}
        </nav>
      </aside>
      <main className="lg:pl-64">
        <DashboardPage />
      </main>
    </div>
  );
}

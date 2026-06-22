import { RefreshCw } from "lucide-react";
import { useEffect, useState } from "react";
import { AIRecommendations } from "../components/dashboard/AIRecommendations";
import { CarbonScoreCard } from "../components/dashboard/CarbonScoreCard";
import { CategoryBreakdownChart } from "../components/dashboard/CategoryBreakdownChart";
import { EmissionTrendChart } from "../components/dashboard/EmissionTrendChart";
import { RecentActivities } from "../components/dashboard/RecentActivities";
import { TopSourcesList } from "../components/dashboard/TopSourcesList";
import { mockActivities, mockDashboard, mockRecommendations } from "../data/mockDashboard";
import { getDashboardAnalytics, getRecentActivities, getRecommendations } from "../services/dashboardApi";
import type { ActivityLog, DashboardAnalytics, Recommendation } from "../types/dashboard";

type LoadState = "loading" | "ready" | "fallback";

export function DashboardPage() {
  const [analytics, setAnalytics] = useState<DashboardAnalytics>(mockDashboard);
  const [activities, setActivities] = useState<ActivityLog[]>(mockActivities);
  const [recommendations, setRecommendations] = useState<Recommendation[]>(mockRecommendations);
  const [loadState, setLoadState] = useState<LoadState>("loading");

  useEffect(() => {
    let isMounted = true;

    async function loadDashboard() {
      try {
        const [analyticsResponse, activitiesResponse, recommendationsResponse] = await Promise.all([
          getDashboardAnalytics(),
          getRecentActivities(),
          getRecommendations()
        ]);

        if (!isMounted) {
          return;
        }

        setAnalytics(analyticsResponse);
        setActivities(activitiesResponse.items);
        setRecommendations(recommendationsResponse.length ? recommendationsResponse : mockRecommendations);
        setLoadState("ready");
      } catch {
        if (isMounted) {
          setLoadState("fallback");
        }
      }
    }

    void loadDashboard();
    return () => {
      isMounted = false;
    };
  }, []);

  return (
    <div className="mx-auto w-full max-w-7xl px-4 py-5 sm:px-6 lg:px-8">
      <header className="mb-5 flex flex-col gap-4 border-b border-carbon-line pb-5 md:flex-row md:items-center md:justify-between">
        <div>
          <p className="text-sm font-medium text-carbon-green">Dashboard</p>
          <h1 className="mt-1 text-2xl font-semibold tracking-normal sm:text-3xl">
            Carbon footprint overview
          </h1>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-carbon-muted">
            Track emissions, spot high-impact sources, and act on coach recommendations.
          </p>
        </div>
        <div className="flex h-10 items-center gap-2 rounded-md border border-carbon-line bg-white px-3 text-sm text-carbon-muted">
          <RefreshCw className={loadState === "loading" ? "animate-spin" : ""} size={16} aria-hidden="true" />
          {loadState === "ready" ? "Live backend data" : loadState === "fallback" ? "Preview data" : "Loading"}
        </div>
      </header>

      <div className="grid gap-5 xl:grid-cols-[360px_1fr]">
        <div className="space-y-5">
          <CarbonScoreCard analytics={analytics} />
          <CategoryBreakdownChart categories={analytics.category_breakdown.categories} />
          <TopSourcesList sources={analytics.top_sources.sources} />
        </div>
        <div className="space-y-5">
          <EmissionTrendChart points={analytics.daily.points} />
          <div className="grid gap-5 lg:grid-cols-[0.95fr_1.05fr]">
            <RecentActivities activities={activities} />
            <AIRecommendations recommendations={recommendations} />
          </div>
        </div>
      </div>
    </div>
  );
}

import type { ActivityLog, DashboardAnalytics, Recommendation } from "../types/dashboard";
import { apiGet } from "./apiClient";

export async function getDashboardAnalytics() {
  return apiGet<DashboardAnalytics>(
    "/analytics/dashboard?start_date=2026-06-01&end_date=2026-06-22&top_sources_limit=5"
  );
}

export async function getRecentActivities() {
  return apiGet<{ items: ActivityLog[]; total: number }>("/activities?limit=6&offset=0");
}

export async function getRecommendations() {
  return apiGet<Recommendation[]>("/ai-coach/recommendations?include_dismissed=false");
}

export type CategoryCode = "transportation" | "food" | "energy";

export interface FootprintPoint {
  period_start: string;
  period_end: string;
  total_co2e_kg: string;
  transportation_co2e_kg: string;
  food_co2e_kg: string;
  energy_co2e_kg: string;
  activity_count: number;
}

export interface CategoryBreakdownItem {
  category: CategoryCode;
  co2e_kg: string;
  percentage: string;
}

export interface TopEmissionSource {
  activity_type: string;
  activity_name: string;
  category: CategoryCode;
  total_co2e_kg: string;
  activity_count: number;
  percentage: string;
}

export interface DashboardAnalytics {
  daily: {
    granularity: string;
    start_date: string;
    end_date: string;
    points: FootprintPoint[];
  };
  weekly: {
    granularity: string;
    start_date: string;
    end_date: string;
    points: FootprintPoint[];
  };
  monthly: {
    granularity: string;
    start_date: string;
    end_date: string;
    points: FootprintPoint[];
  };
  category_breakdown: {
    start_date: string;
    end_date: string;
    total_co2e_kg: string;
    categories: CategoryBreakdownItem[];
  };
  top_sources: {
    start_date: string;
    end_date: string;
    total_co2e_kg: string;
    sources: TopEmissionSource[];
  };
}

export interface ActivityLog {
  id: string;
  activity_type: string;
  category: CategoryCode;
  activity_date: string;
  quantity: string;
  unit: string;
  notes: string | null;
  co2e_kg: string | null;
}

export interface Recommendation {
  id: string;
  title: string;
  message: string;
  category: CategoryCode | "general";
  priority: "high" | "medium" | "low";
  estimated_monthly_saving_kg: string | null;
  action_steps: string[] | null;
}

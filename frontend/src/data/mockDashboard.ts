import type { ActivityLog, DashboardAnalytics, Recommendation } from "../types/dashboard";

export const mockDashboard: DashboardAnalytics = {
  daily: {
    granularity: "daily",
    start_date: "2026-06-01",
    end_date: "2026-06-22",
    points: [
      { period_start: "2026-06-16", period_end: "2026-06-16", total_co2e_kg: "9.2", transportation_co2e_kg: "3.8", food_co2e_kg: "3.4", energy_co2e_kg: "2.0", activity_count: 4 },
      { period_start: "2026-06-17", period_end: "2026-06-17", total_co2e_kg: "7.4", transportation_co2e_kg: "2.2", food_co2e_kg: "2.8", energy_co2e_kg: "2.4", activity_count: 5 },
      { period_start: "2026-06-18", period_end: "2026-06-18", total_co2e_kg: "6.1", transportation_co2e_kg: "1.5", food_co2e_kg: "2.6", energy_co2e_kg: "2.0", activity_count: 4 },
      { period_start: "2026-06-19", period_end: "2026-06-19", total_co2e_kg: "10.8", transportation_co2e_kg: "5.1", food_co2e_kg: "3.2", energy_co2e_kg: "2.5", activity_count: 6 },
      { period_start: "2026-06-20", period_end: "2026-06-20", total_co2e_kg: "5.6", transportation_co2e_kg: "1.1", food_co2e_kg: "2.4", energy_co2e_kg: "2.1", activity_count: 3 },
      { period_start: "2026-06-21", period_end: "2026-06-21", total_co2e_kg: "4.9", transportation_co2e_kg: "0.9", food_co2e_kg: "2.0", energy_co2e_kg: "2.0", activity_count: 3 },
      { period_start: "2026-06-22", period_end: "2026-06-22", total_co2e_kg: "6.8", transportation_co2e_kg: "2.1", food_co2e_kg: "2.7", energy_co2e_kg: "2.0", activity_count: 4 }
    ]
  },
  weekly: { granularity: "weekly", start_date: "2026-06-01", end_date: "2026-06-22", points: [] },
  monthly: { granularity: "monthly", start_date: "2026-06-01", end_date: "2026-06-22", points: [] },
  category_breakdown: {
    start_date: "2026-06-01",
    end_date: "2026-06-22",
    total_co2e_kg: "50.8",
    categories: [
      { category: "transportation", co2e_kg: "16.7", percentage: "33" },
      { category: "food", co2e_kg: "19.1", percentage: "38" },
      { category: "energy", co2e_kg: "15.0", percentage: "29" }
    ]
  },
  top_sources: {
    start_date: "2026-06-01",
    end_date: "2026-06-22",
    total_co2e_kg: "50.8",
    sources: [
      { activity_type: "non_vegetarian", activity_name: "Non Vegetarian Meal", category: "food", total_co2e_kg: "12.5", activity_count: 3, percentage: "25" },
      { activity_type: "car", activity_name: "Car", category: "transportation", total_co2e_kg: "9.6", activity_count: 5, percentage: "19" },
      { activity_type: "electricity", activity_name: "Electricity", category: "energy", total_co2e_kg: "8.2", activity_count: 4, percentage: "16" }
    ]
  }
};

export const mockActivities: ActivityLog[] = [
  { id: "1", activity_type: "car", category: "transportation", activity_date: "2026-06-22", quantity: "20", unit: "km", notes: "Office commute", co2e_kg: "3.840" },
  { id: "2", activity_type: "vegetarian", category: "food", activity_date: "2026-06-22", quantity: "2", unit: "meal", notes: null, co2e_kg: "3.400" },
  { id: "3", activity_type: "electricity", category: "energy", activity_date: "2026-06-21", quantity: "8", unit: "kwh", notes: null, co2e_kg: "6.560" }
];

export const mockRecommendations: Recommendation[] = [
  {
    id: "r1",
    title: "Swap two car trips for metro",
    message: "Transportation is one of your largest sources this week. Try replacing two short car trips with metro rides.",
    category: "transportation",
    priority: "high",
    estimated_monthly_saving_kg: "8.5",
    action_steps: ["Pick two recurring trips", "Compare metro travel time", "Log the replacement trips"]
  },
  {
    id: "r2",
    title: "Trim high-impact meals",
    message: "Food emissions are trending up. Replacing one non-vegetarian meal can create a visible weekly reduction.",
    category: "food",
    priority: "medium",
    estimated_monthly_saving_kg: "6.0",
    action_steps: ["Plan one vegetarian dinner", "Track dairy separately"]
  }
];

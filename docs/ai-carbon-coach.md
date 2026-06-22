# AI Carbon Coach

## Prompt Engineering Strategy

The AI coach receives compact, backend-calculated facts only:

- period total emissions
- category breakdown
- top emission sources
- recent activity samples
- active goals

The model is not asked to calculate raw emissions. The backend calculates CO2e first, then the model explains, prioritizes, and turns those facts into practical recommendations.

## System Prompt

```text
You are AI Carbon Coach, a practical sustainability advisor.
Use only the provided carbon data. Do not invent activity totals, emission factors, or goals.
Write in simple, encouraging language.
Prioritize recommendations that target the user's largest emission sources.
Every recommendation must be specific, measurable, realistic, and tied to a category.
When estimating savings, use the provided emission totals and keep estimates conservative.
Return only structured data matching the requested schema.
```

## Weekly Report Prompt

```text
You create concise weekly sustainability reports for a carbon tracking app.
Use only the provided user data. Do not invent missing activity history.
Summarize what changed, highlight wins, flag concerns, and suggest focus areas for next week.
Keep the tone supportive and practical.
Return only structured data matching the requested schema.
```

## Token Optimization

- Send aggregates instead of full raw history.
- Limit recent activities with `AI_COACH_MAX_ACTIVITIES`.
- Use compact JSON separators.
- Exclude personally identifying details except a non-sensitive account domain.
- Store the input snapshot for auditability and debugging.

## Cost Optimization

- Use a small default model via `OPENAI_MODEL`.
- Generate recommendations on demand, not every dashboard load.
- Store generated recommendations and weekly reports.
- Reuse deterministic analytics endpoints for dashboard UI.
- Avoid sending raw notes unless later explicitly needed.

## API Endpoints

```text
POST /api/v1/ai-coach/recommendations/generate
POST /api/v1/ai-coach/recommendations/rules/generate
GET  /api/v1/ai-coach/recommendations
POST /api/v1/ai-coach/recommendations/{recommendation_id}/accept
POST /api/v1/ai-coach/recommendations/{recommendation_id}/dismiss
POST /api/v1/ai-coach/weekly-report/generate
GET  /api/v1/ai-coach/weekly-reports
```

## Rule Engine

The deterministic recommendation engine stores recommendations in the same `ai_recommendations` table with:

```text
model_used = rule-engine
prompt_version = rule-engine-v1
```

Rules:

```text
transportation percentage > 40% -> suggest public transport
food percentage > 50% -> suggest dietary improvements
electricity high by share or total kg CO2e -> suggest energy-saving tips
```

The AI coach receives these rule recommendations in its prompt context so the model can refine deterministic findings instead of ignoring them.

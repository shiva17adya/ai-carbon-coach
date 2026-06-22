# Carbon Calculation Engine

## Mathematical Formulas

Per activity:

```text
activity_co2e_kg = quantity * emission_factor_kg_co2e_per_unit
```

Category total for a period:

```text
category_co2e_kg = sum(activity_co2e_kg where activity.category = category)
```

Total period emissions:

```text
total_co2e_kg = transportation_co2e_kg + food_co2e_kg + energy_co2e_kg
```

Category percentage:

```text
category_percentage = (category_co2e_kg / total_co2e_kg) * 100
```

When `total_co2e_kg` is zero, category percentage is zero.

## Database Design

The engine uses these tables:

```text
activity_categories
activity_types
emission_factors
daily_activities
carbon_emission_records
```

`emission_factors` stores maintainable conversion factors per activity type, unit, region, and validity window.

`daily_activities` stores user-entered activity logs.

`carbon_emission_records` stores immutable calculation output for each activity, including the factor used at calculation time. This preserves auditability when emission factors are updated later.

## API Endpoints

```text
GET   /api/v1/emissions/factors
POST  /api/v1/emissions/factors
PATCH /api/v1/emissions/factors/{factor_id}
GET   /api/v1/emissions/daily
GET   /api/v1/emissions/weekly
GET   /api/v1/emissions/monthly
GET   /api/v1/emissions/series
```

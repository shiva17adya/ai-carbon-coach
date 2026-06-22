from datetime import UTC, date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from statistics import mean
from uuid import UUID

from fastapi import HTTPException, status

from app.models.ml import FootprintPredictionRun
from app.models.user import User
from app.repositories.ml_repository import MLPredictionRepository
from app.schemas.ml import (
    FeatureEngineeringRead,
    ModelSelectionRead,
    PredictionPointRead,
    PredictionRequest,
    PredictionRunRead,
)

MODEL_VERSION = "v1"
FEATURES = [
    "day_index",
    "day_of_week",
    "is_weekend",
    "lag_1_total_co2e_kg",
    "lag_7_total_co2e_kg",
    "rolling_7_day_avg_co2e_kg",
    "rolling_14_day_avg_co2e_kg",
    "transportation_co2e_kg",
    "food_co2e_kg",
    "energy_co2e_kg",
    "activity_count",
]


class MLPredictionService:
    def __init__(self, predictions: MLPredictionRepository) -> None:
        self.predictions = predictions

    def feature_engineering_info(self) -> FeatureEngineeringRead:
        return FeatureEngineeringRead(
            features=FEATURES,
            target="next_day_total_co2e_kg",
            description=(
                "Daily emission records are aggregated into one row per day. "
                "The training pipeline adds calendar features, category totals, activity count, "
                "lag features, and rolling averages to predict future daily total CO2e."
            ),
        )

    def model_selection_info(self) -> ModelSelectionRead:
        return ModelSelectionRead(
            primary_model="RandomForestRegressor when scikit-learn is installed and enough history exists",
            fallback_model="Weighted moving average with trend and weekday seasonality",
            minimum_training_days=14,
            rationale=(
                "Carbon behavior is non-linear and weekly seasonal, so tree ensembles work well once enough "
                "daily history exists. The fallback keeps predictions available for sparse early users."
            ),
        )

    def predict_next_footprint(self, *, user: User, payload: PredictionRequest) -> PredictionRunRead:
        prediction_start = payload.prediction_start_date or (date.today() + timedelta(days=1))
        prediction_end = prediction_start + timedelta(days=payload.horizon_days - 1)
        training_end = prediction_start - timedelta(days=1)
        training_start = training_end - timedelta(days=payload.training_days - 1)

        raw_rows = self.predictions.daily_feature_rows(user=user, start_date=training_start, end_date=training_end)
        dense_rows = self._densify_rows(raw_rows, training_start, training_end)
        if len(dense_rows) < 14:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="At least 14 training days are required for prediction",
            )

        model_name, mae, forecast_values = self._train_and_forecast(dense_rows, prediction_start, payload.horizon_days)
        residual = mae if mae is not None else self._mean_absolute_delta(dense_rows)
        residual = max(residual, Decimal("1.000"))

        prediction_dicts = []
        for offset, predicted in enumerate(forecast_values):
            prediction_date = prediction_start + timedelta(days=offset)
            value = self._q(max(Decimal("0"), predicted))
            lower = self._q(max(Decimal("0"), value - residual))
            upper = self._q(value + residual)
            prediction_dicts.append(
                {
                    "prediction_date": prediction_date,
                    "predicted_total_co2e_kg": value,
                    "lower_bound_kg": lower,
                    "upper_bound_kg": upper,
                }
            )

        run_values = {
            "user_id": user.id,
            "model_name": model_name,
            "model_version": MODEL_VERSION,
            "training_start_date": training_start,
            "training_end_date": training_end,
            "prediction_start_date": prediction_start,
            "prediction_end_date": prediction_end,
            "horizon_days": payload.horizon_days,
            "training_days": len(dense_rows),
            "mae_kg": self._q(mae) if mae is not None else None,
            "metadata_": {
                "feature_engineering": FEATURES,
                "fallback_used": model_name.startswith("weighted"),
                "stored": payload.store,
            },
        }

        if payload.store:
            run = self.predictions.create_prediction_run(run_values, prediction_dicts)
            return self._run_to_read(user, run)

        preview = FootprintPredictionRun(**run_values)
        preview.id = UUID("00000000-0000-4000-8000-000000000000")
        preview.created_at = None  # type: ignore[assignment]
        return PredictionRunRead(
            id=preview.id,
            model_name=preview.model_name,
            model_version=preview.model_version,
            training_start_date=preview.training_start_date,
            training_end_date=preview.training_end_date,
            prediction_start_date=preview.prediction_start_date,
            prediction_end_date=preview.prediction_end_date,
            horizon_days=preview.horizon_days,
            training_days=preview.training_days,
            mae_kg=preview.mae_kg,
            metadata_=preview.metadata_,
            created_at=datetime.now(UTC),
            predictions=[PredictionPointRead(id=None, **item) for item in prediction_dicts],
        )

    def list_runs(self, user: User, limit: int, offset: int) -> list[PredictionRunRead]:
        return [self._run_to_read(user, run) for run in self.predictions.list_runs(user, limit, offset)]

    def get_run(self, user: User, run_id: UUID) -> PredictionRunRead:
        run = self.predictions.get_run(user, run_id)
        if run is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prediction run not found")
        return self._run_to_read(user, run)

    def _train_and_forecast(self, rows: list[dict], prediction_start: date, horizon_days: int):
        try:
            from sklearn.ensemble import RandomForestRegressor
            from sklearn.metrics import mean_absolute_error
        except Exception:
            return self._fallback_forecast(rows, horizon_days, None)

        if len(rows) < 30:
            return self._fallback_forecast(rows, horizon_days, None)

        matrix = self._feature_matrix(rows)
        targets = [float(row["total_co2e_kg"]) for row in rows]
        split = max(14, int(len(rows) * 0.8))
        train_x, test_x = matrix[:split], matrix[split:]
        train_y, test_y = targets[:split], targets[split:]
        model = RandomForestRegressor(n_estimators=120, random_state=42, min_samples_leaf=2)
        model.fit(train_x, train_y)
        mae = Decimal(str(mean_absolute_error(test_y, model.predict(test_x)))) if test_x else None

        working_rows = [row.copy() for row in rows]
        forecasts: list[Decimal] = []
        for offset in range(horizon_days):
            target_date = prediction_start + timedelta(days=offset)
            feature_row = self._future_feature_row(working_rows, target_date)
            prediction = Decimal(str(model.predict([self._row_to_features(feature_row, working_rows)])[0]))
            prediction = max(Decimal("0"), prediction)
            feature_row["total_co2e_kg"] = prediction
            working_rows.append(feature_row)
            forecasts.append(prediction)
        return "random_forest_regressor", mae, forecasts

    def _fallback_forecast(self, rows: list[dict], horizon_days: int, mae: Decimal | None):
        totals = [Decimal(row["total_co2e_kg"]) for row in rows]
        recent_7 = totals[-7:]
        recent_14 = totals[-14:]
        recent_avg = Decimal(str(mean(recent_7))) if recent_7 else Decimal("0")
        older_avg = Decimal(str(mean(recent_14[:7]))) if len(recent_14) >= 14 else recent_avg
        trend = (recent_avg - older_avg) / Decimal("7")
        weekday_avgs: dict[int, Decimal] = {}
        for weekday in range(7):
            values = [Decimal(row["total_co2e_kg"]) for row in rows if row["date"].weekday() == weekday]
            weekday_avgs[weekday] = Decimal(str(mean(values))) if values else recent_avg

        forecasts = []
        last_date = rows[-1]["date"]
        for day in range(1, horizon_days + 1):
            current_date = last_date + timedelta(days=day)
            seasonal = weekday_avgs[current_date.weekday()]
            predicted = (recent_avg * Decimal("0.65")) + (seasonal * Decimal("0.35")) + (trend * Decimal(day))
            forecasts.append(max(Decimal("0"), predicted))
        return "weighted_moving_average_trend", mae, forecasts

    def _densify_rows(self, raw_rows: list[dict], start_date: date, end_date: date) -> list[dict]:
        by_date = {row["date"]: row for row in raw_rows}
        rows = []
        cursor = start_date
        while cursor <= end_date:
            rows.append(
                by_date.get(
                    cursor,
                    {
                        "date": cursor,
                        "transportation_co2e_kg": Decimal("0"),
                        "food_co2e_kg": Decimal("0"),
                        "energy_co2e_kg": Decimal("0"),
                        "activity_count": 0,
                        "total_co2e_kg": Decimal("0"),
                    },
                )
            )
            cursor += timedelta(days=1)
        return rows

    def _feature_matrix(self, rows: list[dict]) -> list[list[float]]:
        return [self._row_to_features(row, rows[:index]) for index, row in enumerate(rows)]

    def _row_to_features(self, row: dict, history: list[dict] | None = None) -> list[float]:
        history = history or []
        total_history = [Decimal(item["total_co2e_kg"]) for item in history]
        lag_1 = total_history[-1] if total_history else Decimal("0")
        lag_7 = total_history[-7] if len(total_history) >= 7 else lag_1
        rolling_7 = Decimal(str(mean(total_history[-7:]))) if total_history else Decimal("0")
        rolling_14 = Decimal(str(mean(total_history[-14:]))) if total_history else rolling_7
        return [
            float((row["date"] - date(1970, 1, 1)).days),
            float(row["date"].weekday()),
            1.0 if row["date"].weekday() >= 5 else 0.0,
            float(lag_1),
            float(lag_7),
            float(rolling_7),
            float(rolling_14),
            float(row.get("transportation_co2e_kg", 0)),
            float(row.get("food_co2e_kg", 0)),
            float(row.get("energy_co2e_kg", 0)),
            float(row.get("activity_count", 0)),
        ]

    def _future_feature_row(self, rows: list[dict], target_date: date) -> dict:
        recent = rows[-7:]
        avg_transport = Decimal(str(mean([Decimal(row["transportation_co2e_kg"]) for row in recent]))) if recent else Decimal("0")
        avg_food = Decimal(str(mean([Decimal(row["food_co2e_kg"]) for row in recent]))) if recent else Decimal("0")
        avg_energy = Decimal(str(mean([Decimal(row["energy_co2e_kg"]) for row in recent]))) if recent else Decimal("0")
        avg_count = int(round(mean([int(row["activity_count"]) for row in recent]))) if recent else 0
        return {
            "date": target_date,
            "transportation_co2e_kg": avg_transport,
            "food_co2e_kg": avg_food,
            "energy_co2e_kg": avg_energy,
            "activity_count": avg_count,
            "total_co2e_kg": avg_transport + avg_food + avg_energy,
        }

    def _mean_absolute_delta(self, rows: list[dict]) -> Decimal:
        totals = [Decimal(row["total_co2e_kg"]) for row in rows]
        if len(totals) < 2:
            return Decimal("1.000")
        deltas = [abs(totals[index] - totals[index - 1]) for index in range(1, len(totals))]
        return Decimal(str(mean(deltas))).quantize(Decimal("0.001"))

    def _run_to_read(self, user: User, run: FootprintPredictionRun) -> PredictionRunRead:
        predictions = self.predictions.get_run_predictions(user, run.id)
        return PredictionRunRead(
            id=run.id,
            model_name=run.model_name,
            model_version=run.model_version,
            training_start_date=run.training_start_date,
            training_end_date=run.training_end_date,
            prediction_start_date=run.prediction_start_date,
            prediction_end_date=run.prediction_end_date,
            horizon_days=run.horizon_days,
            training_days=run.training_days,
            mae_kg=run.mae_kg,
            metadata_=run.metadata_,
            created_at=run.created_at,
            predictions=[PredictionPointRead.model_validate(prediction) for prediction in predictions],
        )

    def _q(self, value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


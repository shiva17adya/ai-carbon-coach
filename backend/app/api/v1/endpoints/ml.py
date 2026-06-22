from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.repositories.ml_repository import MLPredictionRepository
from app.schemas.ml import FeatureEngineeringRead, ModelSelectionRead, PredictionRequest, PredictionRunRead
from app.services.ml_prediction_service import MLPredictionService

router = APIRouter()


def get_ml_service(db: Session = Depends(get_db)) -> MLPredictionService:
    return MLPredictionService(MLPredictionRepository(db))


@router.get("/features", response_model=FeatureEngineeringRead)
def get_feature_engineering(
    service: MLPredictionService = Depends(get_ml_service),
    current_user: User = Depends(get_current_user),
):
    return service.feature_engineering_info()


@router.get("/model-selection", response_model=ModelSelectionRead)
def get_model_selection(
    service: MLPredictionService = Depends(get_ml_service),
    current_user: User = Depends(get_current_user),
):
    return service.model_selection_info()


@router.post("/footprint/predict", response_model=PredictionRunRead)
def predict_footprint(
    payload: PredictionRequest,
    service: MLPredictionService = Depends(get_ml_service),
    current_user: User = Depends(get_current_user),
):
    return service.predict_next_footprint(user=current_user, payload=payload)


@router.get("/footprint/runs", response_model=list[PredictionRunRead])
def list_prediction_runs(
    limit: int = Query(default=10, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    service: MLPredictionService = Depends(get_ml_service),
    current_user: User = Depends(get_current_user),
):
    return service.list_runs(current_user, limit, offset)


@router.get("/footprint/runs/{run_id}", response_model=PredictionRunRead)
def get_prediction_run(
    run_id: UUID,
    service: MLPredictionService = Depends(get_ml_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_run(current_user, run_id)

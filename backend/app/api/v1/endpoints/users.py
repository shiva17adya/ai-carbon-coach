from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import (
    PasswordChange,
    UserProfileCreate,
    UserProfileRead,
    UserProfileUpdate,
    UserRead,
    UserUpdate,
    UserWithProfileRead,
)
from app.services.user_service import UserService

router = APIRouter()


@router.get("/me", response_model=UserWithProfileRead)
def read_current_user(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model=UserRead)
def update_current_user(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = UserService(UserRepository(db))
    return service.update_current_user(current_user, payload)


@router.post("/me/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    payload: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = UserService(UserRepository(db))
    service.change_password(current_user, payload)
    return None


@router.get("/me/profile", response_model=UserProfileRead)
def read_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = UserService(UserRepository(db))
    return service.get_or_create_profile(current_user)


@router.put("/me/profile", response_model=UserProfileRead)
def upload_profile_details(
    payload: UserProfileCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = UserService(UserRepository(db))
    return service.upload_profile_details(current_user, payload)


@router.patch("/me/profile", response_model=UserProfileRead)
def update_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = UserService(UserRepository(db))
    return service.update_profile(current_user, payload)

from fastapi import HTTPException, status

from app.core.security import get_password_hash, verify_password
from app.models.user import User, UserProfile
from app.repositories.user_repository import UserRepository
from app.schemas.user import PasswordChange, UserProfileCreate, UserProfileUpdate, UserUpdate


class UserService:
    def __init__(self, users: UserRepository) -> None:
        self.users = users

    def update_current_user(self, user: User, payload: UserUpdate) -> User:
        values = payload.model_dump(exclude_unset=True)
        email = values.get("email")
        if email is not None:
            existing_user = self.users.get_by_email(email)
            if existing_user is not None and existing_user.id != user.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="A user with this email already exists",
                )
        if not values:
            return user
        return self.users.update_user(user, values)

    def change_password(self, user: User, payload: PasswordChange) -> None:
        if not verify_password(payload.current_password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect",
            )
        if payload.current_password == payload.new_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New password must be different from current password",
            )

        self.users.update_password(user, get_password_hash(payload.new_password))

    def get_or_create_profile(self, user: User) -> UserProfile:
        profile = self.users.get_profile(user)
        if profile is not None:
            return profile
        return self.users.create_profile(user, {})

    def upload_profile_details(self, user: User, payload: UserProfileCreate) -> UserProfile:
        profile = self.users.get_profile(user)
        values = payload.model_dump()
        if profile is None:
            return self.users.create_profile(user, values)
        return self.users.update_profile(profile, values)

    def update_profile(self, user: User, payload: UserProfileUpdate) -> UserProfile:
        profile = self.get_or_create_profile(user)
        values = payload.model_dump(exclude_unset=True)
        if not values:
            return profile
        return self.users.update_profile(profile, values)

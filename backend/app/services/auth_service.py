from fastapi import HTTPException, status

from app.core.security import get_password_hash, verify_password
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate


class AuthService:
    def __init__(self, users: UserRepository) -> None:
        self.users = users

    def register_user(self, payload: UserCreate) -> User:
        existing_user = self.users.get_by_email(payload.email)
        if existing_user is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this email already exists",
            )

        password_hash = get_password_hash(payload.password)
        return self.users.create(
            email=payload.email,
            password_hash=password_hash,
            full_name=payload.full_name,
        )

    def authenticate_user(self, email: str, password: str) -> User | None:
        user = self.users.get_by_email(email)
        if user is None:
            return None
        if not verify_password(password, user.password_hash):
            return None
        return user

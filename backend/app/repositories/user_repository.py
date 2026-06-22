from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User, UserProfile


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: str | UUID) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        statement = select(User).where(User.email == email.lower())
        return self.db.scalar(statement)

    def create(self, *, email: str, password_hash: str, full_name: str | None = None) -> User:
        user = User(email=email.lower(), password_hash=password_hash, full_name=full_name)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def update_user(self, user: User, values: dict) -> User:
        for key, value in values.items():
            if key == "email" and value is not None:
                value = value.lower()
            setattr(user, key, value)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def update_password(self, user: User, password_hash: str) -> None:
        user.password_hash = password_hash
        self.db.add(user)
        self.db.commit()

    def get_profile(self, user: User) -> UserProfile | None:
        statement = select(UserProfile).where(UserProfile.user_id == user.id)
        return self.db.scalar(statement)

    def create_profile(self, user: User, values: dict) -> UserProfile:
        profile = UserProfile(user_id=user.id, **values)
        self.db.add(profile)
        self.db.commit()
        self.db.refresh(profile)
        return profile

    def update_profile(self, profile: UserProfile, values: dict) -> UserProfile:
        for key, value in values.items():
            setattr(profile, key, value)
        self.db.add(profile)
        self.db.commit()
        self.db.refresh(profile)
        return profile

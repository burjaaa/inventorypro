from datetime import datetime, timezone
from enum import Enum as PyEnum

from sqlalchemy import Boolean, DateTime, Enum, Integer, String
from sqlalchemy.orm import Mapped, mapped_column 

from app.database import base 

class UserRole(str, PyEnum):
    STAFF = "staff"
    MANAGER = "manager"
    ADMIN = "admin"

class User(base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key = True, index = True)
    email: Mapped[str] = mapped_column(String(255), unique = True, index = True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable = False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable = False)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role"),
        default = UserRole.STAFF,
        nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default = True, nullable = False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default = lambda: datetime.now(timezone.utc),
        onupdate = lambda: datetime.now(timezone.utc),
        nullable = False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
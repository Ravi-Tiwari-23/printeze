import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class StaffProfile(Base):
    __tablename__ = "staff_profiles"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    permissions: Mapped[list[str]] = mapped_column(JSON, default=list)
    mfa_ciphertext: Mapped[str] = mapped_column(Text)
    last_totp_counter: Mapped[int] = mapped_column(Integer, default=-1)
    mfa_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)


class StaffSession(Base):
    __tablename__ = "staff_sessions"
    session_id: Mapped[str] = mapped_column(ForeignKey("auth_sessions.id",ondelete="CASCADE"),primary_key=True)
    verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now())


class StaffInvitation(Base):
    __tablename__ = "staff_invitations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String(320), index=True)
    role: Mapped[str] = mapped_column(String(30))
    permissions: Mapped[list[str]] = mapped_column(JSON, default=list)
    token_digest: Mapped[str] = mapped_column(String(64), unique=True)
    mfa_ciphertext: Mapped[str] = mapped_column(Text)
    invited_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RefundAuthorization(Base):
    __tablename__ = "refund_authorizations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    order_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), ForeignKey("orders.id"), unique=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12,2))
    reason: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="REQUESTED")
    requested_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    authorized_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

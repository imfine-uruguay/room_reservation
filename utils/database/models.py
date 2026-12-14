from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class RoomModel(Base):
    __tablename__ = "rooms"

    code = Column(String(1), primary_key=True)
    capacity = Column(Integer, nullable=False)


class ClientProfileModel(Base):
    __tablename__ = "clients"
    __table_args__ = (
        CheckConstraint("age > 0", name="ck_clients_age_positive"),
        CheckConstraint(
            "privacy_consent = 1",
            name="ck_clients_privacy_consent",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(50), nullable=False, index=True)
    email = Column(String(255), nullable=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    age = Column(Integer, nullable=False)
    package = Column(String(100), nullable=False)
    privacy_consent = Column(Boolean, nullable=False)
    consent_version = Column(String(50), nullable=False)
    consented_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(UTC))


class BookingModel(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint("attendees > 0", name="ck_bookings_attendees_positive"),
        CheckConstraint("end_time > start_time", name="ck_bookings_end_after_start"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    room_code = Column(String(1), ForeignKey("rooms.code"), nullable=False, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    attendees = Column(Integer, nullable=False)
    start_time = Column(DateTime, nullable=False, index=True)
    end_time = Column(DateTime, nullable=False)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=True, index=True)


class WaitlistModel(Base):
    __tablename__ = "waitlist_entries"
    __table_args__ = (
        CheckConstraint("attendees > 0", name="ck_waitlist_attendees_positive"),
        CheckConstraint(
            "requested_end_time > requested_start_time",
            name="ck_waitlist_end_after_start",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    room_code = Column(String(1), ForeignKey("rooms.code"), nullable=False, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    attendees = Column(Integer, nullable=False)
    requested_start_time = Column(DateTime, nullable=False, index=True)
    requested_end_time = Column(DateTime, nullable=False)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(UTC))
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=True, index=True)

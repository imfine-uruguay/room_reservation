from dataclasses import dataclass
from datetime import datetime

from calling_agent.domain.value_objects import Email


@dataclass(frozen=True)
class Room:
    """A meeting room with a fixed seating capacity."""

    code: str
    capacity: int


@dataclass
class Booking:
    """A meeting room reservation owned by a single authenticated user."""

    id: int | None
    room_code: str
    user_id: str
    title: str
    attendees: int
    start_time: datetime
    end_time: datetime
    client_id: int | None = None
    participant_name: str | None = None


@dataclass(frozen=True)
class ClientProfile:
    """Personal information authorized by the client for appointment handling."""

    id: int | None
    user_id: str
    first_name: str
    last_name: str
    age: int
    package: str
    privacy_consent: bool
    consent_version: str
    consented_at: datetime
    email: Email | None = None


@dataclass
class WaitlistEntry:
    """A requested appointment waiting for a future slot to become available."""

    id: int | None
    user_id: str
    room_code: str
    title: str
    attendees: int
    requested_start_time: datetime
    requested_end_time: datetime
    created_at: datetime
    client_id: int | None = None

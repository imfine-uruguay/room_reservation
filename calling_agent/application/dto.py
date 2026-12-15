from dataclasses import dataclass
from datetime import datetime


@dataclass
class CreateBookingRequest:
    user_id: str
    room_code: str
    title: str
    attendees: int
    start_time: datetime
    end_time: datetime
    client_first_name: str
    client_last_name: str
    client_age: int
    package: str
    privacy_consent: bool
    client_email: str | None = None


@dataclass
class CancelBookingRequest:
    user_id: str
    booking_id: int


@dataclass
class AvailabilityRequest:
    room_code: str
    start_time: datetime
    end_time: datetime


@dataclass
class BookingView:
    id: int | None
    room_code: str
    user_id: str
    title: str
    attendees: int
    start_time: datetime
    end_time: datetime
    client_id: int | None = None
    participant_name: str | None = None


@dataclass
class JoinWaitlistRequest:
    user_id: str
    room_code: str
    title: str
    attendees: int
    requested_start_time: datetime
    requested_end_time: datetime
    client_first_name: str
    client_last_name: str
    client_age: int
    package: str
    privacy_consent: bool
    client_email: str | None = None


@dataclass
class WaitlistView:
    id: int | None
    user_id: str
    room_code: str
    title: str
    attendees: int
    requested_start_time: datetime
    requested_end_time: datetime
    created_at: datetime
    client_id: int | None = None

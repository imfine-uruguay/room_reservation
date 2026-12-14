from datetime import UTC, datetime

from calling_agent.application.dto import BookingView, CreateBookingRequest
from calling_agent.domain.entities import Booking, ClientProfile
from calling_agent.domain.exceptions import (
    InvalidClientDataError,
    PrivacyConsentRequiredError,
    RoomNotFoundError,
)
from calling_agent.domain.repositories import BookingRepository, RoomRepository
from calling_agent.domain.rules import BookingRules
from calling_agent.domain.value_objects import Email, TimeSlot
from core.logging.logger import setup_logger

logger = setup_logger(__name__)


class CreateBookingUseCase:
    """Creates a new booking after validating every business rule."""

    def __init__(self, booking_repo: BookingRepository, room_repo: RoomRepository, rules: BookingRules):
        self._booking_repo = booking_repo
        self._room_repo = room_repo
        self._rules = rules

    def execute(self, request: CreateBookingRequest) -> BookingView:
        if not request.privacy_consent:
            raise PrivacyConsentRequiredError(
                "Explicit consent is required to store the client's personal data"
            )

        first_name = request.client_first_name.strip()
        last_name = request.client_last_name.strip()
        package = request.package.strip()
        allowed_packages = {
            "Canto",
            "Producción Musical",
            "Producción Audiovisual",
            "Marketing",
            "Todos",
        }
        if not first_name or not last_name:
            raise InvalidClientDataError("First and last name are required")
        if request.client_age < 1 or request.client_age > 120:
            raise InvalidClientDataError("Age must be between 1 and 120")
        if package not in allowed_packages:
            raise InvalidClientDataError("The selected package is invalid")
        email = Email(request.client_email) if request.client_email is not None else None

        room = self._room_repo.get_by_code(request.room_code)
        if room is None:
            raise RoomNotFoundError(f"Room {request.room_code} does not exist")

        slot = TimeSlot(request.start_time, request.end_time)
        self._rules.validate_slot(slot)
        self._rules.validate_capacity(room, request.attendees)
        self._rules.validate_no_overlap(room.code, slot, self._booking_repo)

        booking = Booking(
            id=None,
            room_code=room.code,
            user_id=request.user_id,
            title=request.title,
            attendees=request.attendees,
            start_time=request.start_time,
            end_time=request.end_time,
        )
        client_profile = ClientProfile(
            id=None,
            user_id=request.user_id,
            first_name=first_name,
            last_name=last_name,
            age=request.client_age,
            package=package,
            privacy_consent=True,
            consent_version="DHARMA-DATA-v1",
            consented_at=datetime.now(UTC),
            email=email,
        )
        saved = self._booking_repo.add_with_client(booking, client_profile)
        logger.info(f"Booking created: room={saved.room_code} user={saved.user_id} id={saved.id}")
        return BookingView(**saved.__dict__)

from datetime import UTC, datetime
from datetime import date as date_cls

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field
from sqlalchemy.exc import SQLAlchemyError

from calling_agent.application.dto import (
    CancelBookingRequest,
    CreateBookingRequest,
    JoinWaitlistRequest,
)
from calling_agent.domain.exceptions import BookingDomainError
from calling_agent.infrastructure.container import BookingContainer
from core.logging.logger import setup_logger

logger = setup_logger(__name__)

_DATETIME_FORMAT = "%Y-%m-%d %H:%M"
_NO_BOOKINGS_MESSAGE = (
    "You don't have any active bookings right now. "
    "Would you like help making a new reservation?"
)
_NO_WAITLIST_MESSAGE = "You don't have any appointments in the waitlist."


def _system_failure(action: str) -> str:
    logger.exception("Unexpected error while trying to %s", action)
    return f"Sorry, I couldn't {action} because of a temporary system error. Please try again."


class CreateBookingArgs(BaseModel):
    room_code: str = Field(
        description="DHARMA service code: A=Canto, B=Producción Musical, C=Producción Audiovisual, D=Marketing, E=Proyecto general"
    )
    title: str = Field(description="Course name")
    start_time: str = Field(description="Booking start time, format 'YYYY-MM-DD HH:MM'")
    end_time: str = Field(description="Booking end time, format 'YYYY-MM-DD HH:MM'")
    client_first_name: str = Field(description="Client's first name")
    client_last_name: str = Field(description="Client's last name")
    client_age: int = Field(description="Client's age")
    package: str = Field(
        description="Package: Canto, Producción Musical, Producción Audiovisual, Marketing, or Todos"
    )


class CancelBookingArgs(BaseModel):
    booking_id: int = Field(description="Id of the booking to cancel")


class CheckAvailabilityArgs(BaseModel):
    room_code: str = Field(
        description="DHARMA service code: A=Canto, B=Producción Musical, C=Producción Audiovisual, D=Marketing, E=Proyecto general"
    )
    date: str = Field(description="Day to check, format 'YYYY-MM-DD'")


class ListBookingsArgs(BaseModel):
    pass


class JoinWaitlistArgs(BaseModel):
    room_code: str = Field(
        description="DHARMA service code: A=Canto, B=Producción Musical, C=Producción Audiovisual, D=Marketing, E=Proyecto general"
    )
    title: str = Field(description="Course name")
    requested_start_time: str = Field(
        description="Requested start time, format 'YYYY-MM-DD HH:MM'"
    )
    requested_end_time: str = Field(
        description="Requested end time, format 'YYYY-MM-DD HH:MM'"
    )
    client_first_name: str = Field(description="Client's first name")
    client_last_name: str = Field(description="Client's last name")
    client_age: int = Field(description="Client's age")
    package: str = Field(
        description="Package: Canto, Producción Musical, Producción Audiovisual, Marketing, or Todos"
    )


class CancelWaitlistArgs(BaseModel):
    entry_id: int = Field(description="Id of the waitlist entry to remove")


def build_agent_tools(
    user_id: str,
    container: BookingContainer,
    privacy_consent: bool = False,
) -> list[StructuredTool]:
    """Builds the LangGraph tools bound to the currently authenticated user."""

    def create_booking(
        room_code: str,
        title: str,
        start_time: str,
        end_time: str,
        client_first_name: str,
        client_last_name: str,
        client_age: int,
        package: str,
    ) -> str:
        try:
            request = CreateBookingRequest(
                user_id=user_id,
                room_code=room_code.strip().upper(),
                title=title,
                attendees=2,
                start_time=datetime.strptime(start_time, _DATETIME_FORMAT).replace(tzinfo=UTC),
                end_time=datetime.strptime(end_time, _DATETIME_FORMAT).replace(tzinfo=UTC),
                client_first_name=client_first_name,
                client_last_name=client_last_name,
                client_age=client_age,
                package=package,
                privacy_consent=privacy_consent,
            )
            booking = container.create_booking.execute(request)
            return (
                f"Booking confirmed: id={booking.id}, room={booking.room_code}, "
                f"{start_time} to {end_time}, title='{booking.title}', "
                f"participant='{client_first_name.strip()} {client_last_name.strip()}', "
                f"professor='Miguel', attendees=2"
            )
        except ValueError as e:
            return f"Could not parse the date/time, use 'YYYY-MM-DD HH:MM': {e}"
        except BookingDomainError as e:
            return f"Booking rejected: {e}"
        except (RuntimeError, SQLAlchemyError):
            return _system_failure("create the booking")

    def cancel_booking(booking_id: int) -> str:
        try:
            container.cancel_booking.execute(CancelBookingRequest(user_id=user_id, booking_id=booking_id))
            return f"Booking {booking_id} was cancelled."
        except BookingDomainError as e:
            return f"Could not cancel booking: {e}"
        except (RuntimeError, SQLAlchemyError):
            return _system_failure("cancel the booking")

    def check_availability(room_code: str, date: str) -> str:
        try:
            target_date = date_cls.fromisoformat(date)
            free_slots = container.check_availability.execute(room_code.strip().upper(), target_date)
            if not free_slots:
                return f"Room {room_code} has no free slots on {date}."
            formatted = ", ".join(
                f"{slot.start_time.strftime('%H:%M')}-{slot.end_time.strftime('%H:%M')}" for slot in free_slots
            )
            return f"Free 30-minute blocks for room {room_code} on {date}: {formatted}"
        except ValueError as e:
            return f"Could not parse the date, use 'YYYY-MM-DD': {e}"
        except BookingDomainError as e:
            return f"Could not check availability: {e}"
        except (RuntimeError, SQLAlchemyError):
            return _system_failure("check room availability")

    def list_my_bookings() -> str:
        try:
            bookings = container.list_bookings.execute(user_id)
            if not bookings:
                return _NO_BOOKINGS_MESSAGE
            lines = [
                f"id={b.id} room={b.room_code} {b.start_time.strftime(_DATETIME_FORMAT)} -> "
                f"{b.end_time.strftime('%H:%M')} title='{b.title}' attendees={b.attendees}"
                for b in bookings
            ]
            return "\n".join(lines)
        except (RuntimeError, SQLAlchemyError):
            return _system_failure("retrieve your bookings")

    def get_latest_booking() -> str:
        try:
            booking = container.list_bookings.execute_latest(user_id)
            if booking is None:
                return _NO_BOOKINGS_MESSAGE
            return (
                f"id={booking.id} room={booking.room_code} "
                f"{booking.start_time.strftime(_DATETIME_FORMAT)} -> "
                f"{booking.end_time.strftime('%H:%M')} title='{booking.title}' "
                f"attendees={booking.attendees} "
                f"participant='{booking.participant_name or ''}'"
            )
        except (RuntimeError, SQLAlchemyError):
            return _system_failure("retrieve your latest booking")

    def join_waitlist(
        room_code: str,
        title: str,
        requested_start_time: str,
        requested_end_time: str,
        client_first_name: str,
        client_last_name: str,
        client_age: int,
        package: str,
    ) -> str:
        try:
            request = JoinWaitlistRequest(
                user_id=user_id,
                room_code=room_code.strip().upper(),
                title=title,
                attendees=2,
                requested_start_time=datetime.strptime(
                    requested_start_time, _DATETIME_FORMAT
                ).replace(tzinfo=UTC),
                requested_end_time=datetime.strptime(
                    requested_end_time, _DATETIME_FORMAT
                ).replace(tzinfo=UTC),
                client_first_name=client_first_name,
                client_last_name=client_last_name,
                client_age=client_age,
                package=package,
                privacy_consent=privacy_consent,
            )
            entry = container.join_waitlist.execute(request)
            return (
                f"Waitlist entry confirmed: id={entry.id}, service={entry.room_code}, "
                f"{requested_start_time} to {requested_end_time}, title='{entry.title}', "
                f"participant='{client_first_name.strip()} {client_last_name.strip()}', "
                f"professor='Miguel', attendees=2"
            )
        except ValueError as e:
            return f"Could not parse the date/time, use 'YYYY-MM-DD HH:MM': {e}"
        except BookingDomainError as e:
            return f"Waitlist request rejected: {e}"
        except (RuntimeError, SQLAlchemyError):
            return _system_failure("add the appointment to the waitlist")

    def list_waitlist() -> str:
        try:
            entries = container.list_waitlist.execute(user_id)
            if not entries:
                return _NO_WAITLIST_MESSAGE
            lines = [
                f"id={entry.id} service={entry.room_code} "
                f"{entry.requested_start_time.strftime(_DATETIME_FORMAT)} -> "
                f"{entry.requested_end_time.strftime('%H:%M')} "
                f"title='{entry.title}' attendees={entry.attendees}"
                for entry in entries
            ]
            return "\n".join(lines)
        except (RuntimeError, SQLAlchemyError):
            return _system_failure("retrieve your waitlist")

    def cancel_waitlist(entry_id: int) -> str:
        try:
            container.cancel_waitlist.execute(user_id, entry_id)
            return f"Waitlist entry {entry_id} was removed."
        except BookingDomainError as e:
            return f"Could not remove waitlist entry: {e}"
        except (RuntimeError, SQLAlchemyError):
            return _system_failure("remove the waitlist entry")

    return [
        StructuredTool.from_function(
            func=create_booking,
            name="create_booking",
            description="Create a confirmed DHARMA appointment for the active user.",
            args_schema=CreateBookingArgs,
        ),
        StructuredTool.from_function(
            func=cancel_booking,
            name="cancel_booking",
            description="Cancel one of the active user's own bookings by id.",
            args_schema=CancelBookingArgs,
        ),
        StructuredTool.from_function(
            func=check_availability,
            name="check_availability",
            description="List free 30-minute blocks for a DHARMA service on a given day.",
            args_schema=CheckAvailabilityArgs,
        ),
        StructuredTool.from_function(
            func=list_my_bookings,
            name="list_my_bookings",
            description="List every booking belonging to the active user. Use only when they ask for all or multiple bookings.",
            args_schema=ListBookingsArgs,
        ),
        StructuredTool.from_function(
            func=get_latest_booking,
            name="get_latest_booking",
            description=(
                "Get only the active user's most recently created booking (highest booking ID). "
                "Use for requests about the last/latest booking or a singular booking without a specified ID."
            ),
            args_schema=ListBookingsArgs,
        ),
        StructuredTool.from_function(
            func=join_waitlist,
            name="join_waitlist",
            description="Add a requested DHARMA appointment to the user's waitlist.",
            args_schema=JoinWaitlistArgs,
        ),
        StructuredTool.from_function(
            func=list_waitlist,
            name="list_waitlist",
            description="List the active user's pending waitlist appointments.",
            args_schema=ListBookingsArgs,
        ),
        StructuredTool.from_function(
            func=cancel_waitlist,
            name="cancel_waitlist",
            description="Remove one of the active user's own waitlist entries by id.",
            args_schema=CancelWaitlistArgs,
        ),
    ]

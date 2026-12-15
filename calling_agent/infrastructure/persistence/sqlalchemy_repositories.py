from datetime import UTC, datetime

from sqlalchemy.orm import sessionmaker

from calling_agent.domain.entities import (
    Booking,
    ClientProfile,
    Room,
    WaitlistEntry,
)
from calling_agent.domain.repositories import (
    BookingRepository,
    RoomRepository,
    WaitlistRepository,
)
from core.exceptions.exceptions_decorators import handle_service_exceptions
from core.logging.logger import setup_logger
from utils.database.models import (
    BookingModel,
    ClientProfileModel,
    RoomModel,
    WaitlistModel,
)

logger = setup_logger(__name__)


def _as_utc(moment: datetime) -> datetime:
    if moment.tzinfo is None:
        return moment.replace(tzinfo=UTC)
    return moment.astimezone(UTC)


def _to_room(model: RoomModel) -> Room:
    return Room(code=model.code, capacity=model.capacity)


def _to_booking(
    model: BookingModel,
    client_model: ClientProfileModel | None = None,
) -> Booking:
    participant_name = None
    if client_model is not None:
        participant_name = f"{client_model.first_name} {client_model.last_name}".strip()

    return Booking(
        id=model.id,
        room_code=model.room_code,
        user_id=model.user_id,
        title=model.title,
        attendees=model.attendees,
        start_time=_as_utc(model.start_time),
        end_time=_as_utc(model.end_time),
        client_id=model.client_id,
        participant_name=participant_name,
    )


def _to_waitlist_entry(model: WaitlistModel) -> WaitlistEntry:
    return WaitlistEntry(
        id=model.id,
        room_code=model.room_code,
        user_id=model.user_id,
        title=model.title,
        attendees=model.attendees,
        requested_start_time=_as_utc(model.requested_start_time),
        requested_end_time=_as_utc(model.requested_end_time),
        created_at=_as_utc(model.created_at),
        client_id=model.client_id,
    )


class SqlAlchemyRoomRepository(RoomRepository):
    def __init__(self, session_factory: sessionmaker):
        self._session_factory = session_factory

    @handle_service_exceptions(logger)
    def get_all(self) -> list[Room]:
        with self._session_factory() as session:
            return [_to_room(m) for m in session.query(RoomModel).all()]

    @handle_service_exceptions(logger)
    def get_by_code(self, code: str) -> Room | None:
        with self._session_factory() as session:
            model = session.get(RoomModel, code)
            return _to_room(model) if model else None


class SqlAlchemyBookingRepository(BookingRepository):
    def __init__(self, session_factory: sessionmaker):
        self._session_factory = session_factory

    @handle_service_exceptions(logger)
    def add(self, booking: Booking) -> Booking:
        with self._session_factory() as session:
            model = BookingModel(
                room_code=booking.room_code,
                user_id=booking.user_id,
                title=booking.title,
                attendees=booking.attendees,
                start_time=_as_utc(booking.start_time),
                end_time=_as_utc(booking.end_time),
            )
            session.add(model)
            session.commit()
            session.refresh(model)
            return _to_booking(model)

    @handle_service_exceptions(logger)
    def add_with_client(
        self,
        booking: Booking,
        client_profile: ClientProfile,
    ) -> Booking:
        with self._session_factory() as session:
            client_model = ClientProfileModel(
                user_id=client_profile.user_id,
                email=str(client_profile.email) if client_profile.email is not None else None,
                first_name=client_profile.first_name,
                last_name=client_profile.last_name,
                age=client_profile.age,
                package=client_profile.package,
                privacy_consent=client_profile.privacy_consent,
                consent_version=client_profile.consent_version,
                consented_at=_as_utc(client_profile.consented_at),
            )
            session.add(client_model)
            session.flush()

            model = BookingModel(
                room_code=booking.room_code,
                user_id=booking.user_id,
                title=booking.title,
                attendees=booking.attendees,
                start_time=_as_utc(booking.start_time),
                end_time=_as_utc(booking.end_time),
                client_id=client_model.id,
            )
            session.add(model)
            session.commit()
            session.refresh(model)
            return _to_booking(model)

    @handle_service_exceptions(logger)
    def get_by_id(self, booking_id: int) -> Booking | None:
        with self._session_factory() as session:
            model = session.get(BookingModel, booking_id)
            return _to_booking(model) if model else None

    @handle_service_exceptions(logger)
    def list_for_room_between(self, room_code: str, start: datetime, end: datetime) -> list[Booking]:
        with self._session_factory() as session:
            models = (
                session.query(BookingModel)
                .filter(
                    BookingModel.room_code == room_code,
                    BookingModel.start_time < end,
                    BookingModel.end_time > start,
                )
                .all()
            )
            return [_to_booking(m) for m in models]

    @handle_service_exceptions(logger)
    def list_for_user(self, user_id: str) -> list[Booking]:
        with self._session_factory() as session:
            models = (
                session.query(BookingModel)
                .filter(BookingModel.user_id == user_id)
                .order_by(BookingModel.start_time)
                .all()
            )
            bookings = []
            for model in models:
                client_model = (
                    session.get(ClientProfileModel, model.client_id)
                    if model.client_id is not None
                    else None
                )
                bookings.append(_to_booking(model, client_model))
            return bookings

    @handle_service_exceptions(logger)
    def delete(self, booking_id: int) -> None:
        with self._session_factory() as session:
            model = session.get(BookingModel, booking_id)
            if model is not None:
                session.delete(model)
                session.commit()


class SqlAlchemyWaitlistRepository(WaitlistRepository):
    def __init__(self, session_factory: sessionmaker):
        self._session_factory = session_factory

    @handle_service_exceptions(logger)
    def add(self, entry: WaitlistEntry) -> WaitlistEntry:
        with self._session_factory() as session:
            model = WaitlistModel(
                room_code=entry.room_code,
                user_id=entry.user_id,
                title=entry.title,
                attendees=entry.attendees,
                requested_start_time=_as_utc(entry.requested_start_time),
                requested_end_time=_as_utc(entry.requested_end_time),
                created_at=_as_utc(entry.created_at),
            )
            session.add(model)
            session.commit()
            session.refresh(model)
            return _to_waitlist_entry(model)

    @handle_service_exceptions(logger)
    def add_with_client(
        self,
        entry: WaitlistEntry,
        client_profile: ClientProfile,
    ) -> WaitlistEntry:
        with self._session_factory() as session:
            client_model = ClientProfileModel(
                user_id=client_profile.user_id,
                email=str(client_profile.email) if client_profile.email is not None else None,
                first_name=client_profile.first_name,
                last_name=client_profile.last_name,
                age=client_profile.age,
                package=client_profile.package,
                privacy_consent=client_profile.privacy_consent,
                consent_version=client_profile.consent_version,
                consented_at=_as_utc(client_profile.consented_at),
            )
            session.add(client_model)
            session.flush()

            model = WaitlistModel(
                room_code=entry.room_code,
                user_id=entry.user_id,
                title=entry.title,
                attendees=entry.attendees,
                requested_start_time=_as_utc(entry.requested_start_time),
                requested_end_time=_as_utc(entry.requested_end_time),
                created_at=_as_utc(entry.created_at),
                client_id=client_model.id,
            )
            session.add(model)
            session.commit()
            session.refresh(model)
            return _to_waitlist_entry(model)

    @handle_service_exceptions(logger)
    def get_by_id(self, entry_id: int) -> WaitlistEntry | None:
        with self._session_factory() as session:
            model = session.get(WaitlistModel, entry_id)
            return _to_waitlist_entry(model) if model else None

    @handle_service_exceptions(logger)
    def list_for_user(self, user_id: str) -> list[WaitlistEntry]:
        with self._session_factory() as session:
            models = (
                session.query(WaitlistModel)
                .filter(WaitlistModel.user_id == user_id)
                .order_by(WaitlistModel.created_at)
                .all()
            )
            return [_to_waitlist_entry(model) for model in models]

    @handle_service_exceptions(logger)
    def delete(self, entry_id: int) -> None:
        with self._session_factory() as session:
            model = session.get(WaitlistModel, entry_id)
            if model is not None:
                session.delete(model)
                session.commit()

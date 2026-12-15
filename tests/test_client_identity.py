from datetime import UTC, datetime, time

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from calling_agent.application.dto import CreateBookingRequest
from calling_agent.application.use_cases.create_booking import CreateBookingUseCase
from calling_agent.domain.exceptions import InvalidClientDataError
from calling_agent.domain.rules import BookingRules
from calling_agent.infrastructure.persistence.sqlalchemy_repositories import (
    SqlAlchemyBookingRepository,
    SqlAlchemyRoomRepository,
)
from utils.database.models import Base, ClientProfileModel, RoomModel


def test_booking_persists_authorized_client_profile_and_links_it() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    with session_factory() as session:
        session.add(RoomModel(code="A", capacity=4))
        session.commit()

    rules = BookingRules(
        slot_minutes=30,
        max_duration_minutes=180,
        business_start=time(8),
        business_end=time(20),
    )
    booking_repo = SqlAlchemyBookingRepository(session_factory)
    use_case = CreateBookingUseCase(
        booking_repo,
        SqlAlchemyRoomRepository(session_factory),
        rules,
    )

    booking = use_case.execute(
        CreateBookingRequest(
            user_id="user-1",
            room_code="A",
            title="Audición vocal",
            attendees=2,
            start_time=datetime(2026, 12, 14, 10, tzinfo=UTC),
            end_time=datetime(2026, 12, 14, 11, tzinfo=UTC),
            client_first_name="Ana",
            client_last_name="Pérez",
            client_age=28,
            package="Canto",
            privacy_consent=True,
            client_email="ana@example.com",
        )
    )

    assert booking.client_id is not None
    with session_factory() as session:
        profile = session.get(ClientProfileModel, booking.client_id)
        assert profile is not None
        assert profile.first_name == "Ana"
        assert profile.last_name == "Pérez"
        assert profile.age == 28
        assert profile.package == "Canto"
        assert profile.privacy_consent is True
        assert profile.consent_version == "DHARMA-DATA-v1"
        assert profile.email == "ana@example.com"

    stored_booking = booking_repo.list_for_user("user-1")[0]
    assert stored_booking.participant_name == "Ana Pérez"


def test_booking_rejects_invalid_client_email() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    with session_factory() as session:
        session.add(RoomModel(code="A", capacity=4))
        session.commit()

    rules = BookingRules(
        slot_minutes=30,
        max_duration_minutes=180,
        business_start=time(8),
        business_end=time(20),
    )
    use_case = CreateBookingUseCase(
        SqlAlchemyBookingRepository(session_factory),
        SqlAlchemyRoomRepository(session_factory),
        rules,
    )

    with pytest.raises(InvalidClientDataError, match="Email format is invalid"):
        use_case.execute(
            CreateBookingRequest(
                user_id="user-1",
                room_code="A",
                title="Audición vocal",
                attendees=2,
                start_time=datetime(2026, 12, 14, 10, tzinfo=UTC),
                end_time=datetime(2026, 12, 14, 11, tzinfo=UTC),
                client_first_name="Ana",
                client_last_name="Pérez",
                client_age=28,
                package="Canto",
                privacy_consent=True,
                client_email="invalid-email",
            )
        )

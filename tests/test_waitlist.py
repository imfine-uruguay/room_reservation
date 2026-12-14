from datetime import UTC, datetime, time

import pytest

from calling_agent.application.dto import JoinWaitlistRequest
from calling_agent.application.use_cases.cancel_waitlist import CancelWaitlistUseCase
from calling_agent.application.use_cases.join_waitlist import JoinWaitlistUseCase
from calling_agent.domain.entities import Room, WaitlistEntry
from calling_agent.domain.exceptions import NotOwnerError
from calling_agent.domain.rules import BookingRules


class FakeRoomRepository:
    def get_by_code(self, code: str) -> Room | None:
        return Room(code=code, capacity=4)


class FakeWaitlistRepository:
    def __init__(self) -> None:
        self.entries: dict[int, WaitlistEntry] = {}

    def add(self, entry: WaitlistEntry) -> WaitlistEntry:
        saved = WaitlistEntry(
            id=7,
            user_id=entry.user_id,
            room_code=entry.room_code,
            title=entry.title,
            attendees=entry.attendees,
            requested_start_time=entry.requested_start_time,
            requested_end_time=entry.requested_end_time,
            created_at=entry.created_at,
        )
        self.entries[7] = saved
        return saved

    def add_with_client(self, entry: WaitlistEntry, client_profile) -> WaitlistEntry:
        saved = self.add(entry)
        self.entries[saved.id] = WaitlistEntry(
            id=saved.id,
            user_id=saved.user_id,
            room_code=saved.room_code,
            title=saved.title,
            attendees=saved.attendees,
            requested_start_time=saved.requested_start_time,
            requested_end_time=saved.requested_end_time,
            created_at=saved.created_at,
            client_id=11,
        )
        return self.entries[saved.id]

    def get_by_id(self, entry_id: int) -> WaitlistEntry | None:
        return self.entries.get(entry_id)

    def list_for_user(self, user_id: str) -> list[WaitlistEntry]:
        return [entry for entry in self.entries.values() if entry.user_id == user_id]

    def delete(self, entry_id: int) -> None:
        self.entries.pop(entry_id, None)


def _rules() -> BookingRules:
    return BookingRules(
        slot_minutes=30,
        max_duration_minutes=180,
        business_start=time(8),
        business_end=time(20),
    )


def test_join_waitlist_validates_service_capacity_and_slot() -> None:
    repo = FakeWaitlistRepository()
    use_case = JoinWaitlistUseCase(repo, FakeRoomRepository(), _rules())

    result = use_case.execute(
        JoinWaitlistRequest(
            user_id="user-1",
            room_code="A",
            title="Audición vocal",
            attendees=3,
            requested_start_time=datetime(2026, 12, 14, 10, tzinfo=UTC),
            requested_end_time=datetime(2026, 12, 14, 11, tzinfo=UTC),
            client_first_name="Ana",
            client_last_name="Pérez",
            client_age=28,
            package="Canto",
            privacy_consent=True,
        )
    )

    assert result.id == 7
    assert result.client_id == 11
    assert result.title == "Audición vocal"
    assert repo.entries[7].user_id == "user-1"


def test_cancel_waitlist_rejects_another_users_entry() -> None:
    repo = FakeWaitlistRepository()
    repo.entries[7] = WaitlistEntry(
        id=7,
        user_id="user-1",
        room_code="A",
        title="Audición vocal",
        attendees=3,
        requested_start_time=datetime(2026, 12, 14, 10, tzinfo=UTC),
        requested_end_time=datetime(2026, 12, 14, 11, tzinfo=UTC),
        created_at=datetime(2026, 12, 13, 10, tzinfo=UTC),
    )

    with pytest.raises(NotOwnerError):
        CancelWaitlistUseCase(repo).execute("user-2", 7)

    assert 7 in repo.entries

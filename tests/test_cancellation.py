from types import SimpleNamespace

import pytest

from calling_agent.application.dto import CancelBookingRequest
from calling_agent.application.use_cases.cancel_booking import CancelBookingUseCase
from calling_agent.domain.exceptions import NotOwnerError


class InMemoryBookingRepository:
    def __init__(self) -> None:
        self.bookings = {2: SimpleNamespace(id=2, user_id="user-1")}

    def get_by_id(self, booking_id: int):
        return self.bookings.get(booking_id)

    def delete(self, booking_id: int) -> None:
        self.bookings.pop(booking_id, None)


def test_confirmed_cancellation_removes_the_booking() -> None:
    repository = InMemoryBookingRepository()
    use_case = CancelBookingUseCase(repository)

    use_case.execute(CancelBookingRequest(user_id="user-1", booking_id=2))

    assert 2 not in repository.bookings


def test_cancellation_does_not_remove_another_users_booking() -> None:
    repository = InMemoryBookingRepository()
    repository.bookings[2].user_id = "another-user"
    use_case = CancelBookingUseCase(repository)

    with pytest.raises(NotOwnerError):
        use_case.execute(CancelBookingRequest(user_id="user-1", booking_id=2))

    assert 2 in repository.bookings

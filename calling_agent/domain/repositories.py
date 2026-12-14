from abc import ABC, abstractmethod
from datetime import datetime

from calling_agent.domain.entities import (
    Booking,
    ClientProfile,
    Room,
    WaitlistEntry,
)


class RoomRepository(ABC):
    """Port for read access to the fixed set of meeting rooms."""

    @abstractmethod
    def get_all(self) -> list[Room]: ...

    @abstractmethod
    def get_by_code(self, code: str) -> Room | None: ...


class BookingRepository(ABC):
    """Port for persisting and querying bookings."""

    @abstractmethod
    def add(self, booking: Booking) -> Booking: ...

    @abstractmethod
    def add_with_client(
        self,
        booking: Booking,
        client_profile: ClientProfile,
    ) -> Booking: ...

    @abstractmethod
    def get_by_id(self, booking_id: int) -> Booking | None: ...

    @abstractmethod
    def list_for_room_between(self, room_code: str, start: datetime, end: datetime) -> list[Booking]: ...

    @abstractmethod
    def list_for_user(self, user_id: str) -> list[Booking]: ...

    @abstractmethod
    def delete(self, booking_id: int) -> None: ...


class WaitlistRepository(ABC):
    """Port for persisting and querying appointment waitlist entries."""

    @abstractmethod
    def add(self, entry: WaitlistEntry) -> WaitlistEntry: ...

    @abstractmethod
    def add_with_client(
        self,
        entry: WaitlistEntry,
        client_profile: ClientProfile,
    ) -> WaitlistEntry: ...

    @abstractmethod
    def get_by_id(self, entry_id: int) -> WaitlistEntry | None: ...

    @abstractmethod
    def list_for_user(self, user_id: str) -> list[WaitlistEntry]: ...

    @abstractmethod
    def delete(self, entry_id: int) -> None: ...

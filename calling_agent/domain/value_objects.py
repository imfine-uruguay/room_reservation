import re
from dataclasses import dataclass
from datetime import datetime

from calling_agent.domain.exceptions import InvalidClientDataError

_EMAIL_PATTERN = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+"
    r"@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$"
)


@dataclass(frozen=True)
class TimeSlot:
    """An immutable [start, end) time range used to validate bookings."""

    start: datetime
    end: datetime

    def duration_minutes(self) -> int:
        return int((self.end - self.start).total_seconds() // 60)

    def overlaps(self, other: "TimeSlot") -> bool:
        return self.start < other.end and other.start < self.end

    def is_block_aligned(self, block_minutes: int) -> bool:
        """True if both start and end fall exactly on a block boundary."""
        return (
            self.start.second == 0
            and self.start.microsecond == 0
            and self.start.minute % block_minutes == 0
            and self.end.second == 0
            and self.end.microsecond == 0
            and self.end.minute % block_minutes == 0
        )


@dataclass(frozen=True)
class Email:
    """A normalized email address accepted by the client domain."""

    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str):
            raise InvalidClientDataError("Email must be a string")

        normalized = self.value.strip()
        if not normalized or _EMAIL_PATTERN.fullmatch(normalized) is None:
            raise InvalidClientDataError("Email format is invalid")

        object.__setattr__(self, "value", normalized)

    def __str__(self) -> str:
        return self.value

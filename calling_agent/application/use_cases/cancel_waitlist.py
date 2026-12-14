from calling_agent.domain.exceptions import NotOwnerError, WaitlistNotFoundError
from calling_agent.domain.repositories import WaitlistRepository


class CancelWaitlistUseCase:
    """Removes a waitlist entry only when it belongs to the active user."""

    def __init__(self, waitlist_repo: WaitlistRepository):
        self._waitlist_repo = waitlist_repo

    def execute(self, user_id: str, entry_id: int) -> None:
        entry = self._waitlist_repo.get_by_id(entry_id)
        if entry is None:
            raise WaitlistNotFoundError(f"Waitlist entry {entry_id} does not exist")
        if entry.user_id != user_id:
            raise NotOwnerError("You can only remove your own waitlist entries")
        self._waitlist_repo.delete(entry_id)

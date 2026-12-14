from calling_agent.application.dto import WaitlistView
from calling_agent.domain.repositories import WaitlistRepository


class ListWaitlistUseCase:
    """Lists waitlist entries belonging to the active user."""

    def __init__(self, waitlist_repo: WaitlistRepository):
        self._waitlist_repo = waitlist_repo

    def execute(self, user_id: str) -> list[WaitlistView]:
        entries = self._waitlist_repo.list_for_user(user_id)
        return [WaitlistView(**entry.__dict__) for entry in entries]

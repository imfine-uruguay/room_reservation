from datetime import datetime, timedelta, timezone

from auth.domain.entities import User
from calling_agent.application.agent import graph_builder


def test_agent_prompt_includes_current_local_date(monkeypatch) -> None:
    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            current = cls(2026, 12, 9, 9, 0, tzinfo=timezone(timedelta(hours=-3)))
            return current if tz is None else current.astimezone(tz)

    captured: dict[str, object] = {}
    monkeypatch.setattr(graph_builder, "datetime", FixedDateTime)
    monkeypatch.setattr(graph_builder, "build_agent_tools", lambda *_: [])
    monkeypatch.setattr(graph_builder, "build_chat_model", lambda: object())
    monkeypatch.setattr(
        graph_builder,
        "create_agent",
        lambda **kwargs: captured.update(kwargs) or kwargs,
    )

    graph_builder.build_agent_for_user(User(user_id="user-1", display_name="User One"))

    prompt = captured["system_prompt"]
    assert isinstance(prompt, str)
    assert "The current local date is 2026-12-09." in prompt
    assert "never ask the user to provide a known value again" in " ".join(prompt.split())

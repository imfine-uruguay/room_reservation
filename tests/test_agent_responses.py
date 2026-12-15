from datetime import UTC, datetime
from types import SimpleNamespace

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from sqlalchemy.exc import SQLAlchemyError

from calling_agent.application.agent.responses import (
    extract_agent_reply,
    format_conversation_history,
)
from calling_agent.application.agent.tools import build_agent_tools

_EMPTY_BOOKINGS_REPLY = (
    "You don't have any active bookings right now. "
    "Would you like help making a new reservation?"
)


def test_empty_booking_result_is_user_facing_when_final_agent_message_is_blank() -> None:
    messages = [
        HumanMessage(content="Show my bookings"),
        AIMessage(content=""),
        ToolMessage(content=_EMPTY_BOOKINGS_REPLY, tool_call_id="list-bookings"),
        AIMessage(content="  "),
    ]

    assert extract_agent_reply(messages) == _EMPTY_BOOKINGS_REPLY


def test_agent_with_no_assistant_or_tool_text_has_no_reply() -> None:
    messages = [HumanMessage(content="Hello"), AIMessage(content=" \n")]

    assert extract_agent_reply(messages) is None


def test_history_includes_tool_result_if_agent_reply_was_blank() -> None:
    messages = [
        HumanMessage(content="Show my bookings"),
        ToolMessage(content=_EMPTY_BOOKINGS_REPLY, tool_call_id="list-bookings"),
        AIMessage(content=""),
    ]

    assert format_conversation_history(messages) == [
        {"role": "user", "content": "Show my bookings"},
        {"role": "assistant", "content": _EMPTY_BOOKINGS_REPLY},
    ]


def test_list_bookings_tool_explains_empty_booking_list() -> None:
    container = SimpleNamespace(
        list_bookings=SimpleNamespace(execute=lambda _: []),
    )
    list_tool = next(
        tool
        for tool in build_agent_tools("user-1", container)
        if tool.name == "list_my_bookings"
    )

    assert list_tool.invoke({}) == _EMPTY_BOOKINGS_REPLY


def test_list_bookings_tool_returns_a_friendly_database_error() -> None:
    def fail_to_list(_: str) -> list:
        raise SQLAlchemyError("database unavailable")

    container = SimpleNamespace(
        list_bookings=SimpleNamespace(execute=fail_to_list),
    )
    list_tool = next(
        tool
        for tool in build_agent_tools("user-1", container)
        if tool.name == "list_my_bookings"
    )

    assert "temporary system error" in list_tool.invoke({})


def test_latest_booking_tool_returns_persisted_participant_name() -> None:
    booking = SimpleNamespace(
        id=1,
        room_code="A",
        start_time=datetime(2026, 12, 20, 12, tzinfo=UTC),
        end_time=datetime(2026, 12, 20, 15, tzinfo=UTC),
        title="ensayo de canción",
        attendees=2,
        participant_name="Ana Pérez",
    )
    container = SimpleNamespace(
        list_bookings=SimpleNamespace(execute_latest=lambda _: booking),
    )
    latest_tool = next(
        tool
        for tool in build_agent_tools("user-1", container)
        if tool.name == "get_latest_booking"
    )

    assert "participant='Ana Pérez'" in latest_tool.invoke({})


def test_create_booking_tool_returns_attendee_count() -> None:
    booking = SimpleNamespace(
        id=1,
        room_code="A",
        title="ensayo de canción",
        attendees=1,
    )
    container = SimpleNamespace(
        create_booking=SimpleNamespace(execute=lambda _: booking),
    )
    create_tool = next(
        tool
        for tool in build_agent_tools("user-1", container, privacy_consent=True)
        if tool.name == "create_booking"
    )

    result = create_tool.invoke(
        {
            "room_code": "A",
            "title": "ensayo de canción",
            "start_time": "2026-12-20 12:00",
            "end_time": "2026-12-20 15:00",
            "client_first_name": "Ana",
            "client_last_name": "Pérez",
            "client_age": 28,
            "package": "Canto",
        }
    )

    assert "attendees=2" in result
    assert "participant='Ana Pérez'" in result
    assert "professor='Miguel'" in result

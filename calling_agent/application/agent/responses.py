from collections.abc import Sequence
from typing import Any

from langchain_core.messages import BaseMessage


def _content_text(content: Any) -> str:
    if isinstance(content, str):
        return content.strip()
    if not isinstance(content, list):
        return ""

    text_parts = []
    for part in content:
        if isinstance(part, str):
            text_parts.append(part)
        elif isinstance(part, dict) and isinstance(part.get("text"), str):
            text_parts.append(part["text"])
    return "\n".join(text_parts).strip()


def extract_agent_reply(messages: Sequence[BaseMessage]) -> str | None:
    for message in reversed(messages):
        if message.type not in {"ai", "tool"}:
            continue
        reply = _content_text(message.content)
        if reply:
            return reply
    return None


def format_conversation_history(
    messages: Sequence[BaseMessage],
) -> list[dict[str, str]]:
    history = []
    pending_tool_reply = ""

    for message in messages:
        content = _content_text(message.content)
        if message.type == "human":
            if pending_tool_reply:
                history.append({"role": "assistant", "content": pending_tool_reply})
                pending_tool_reply = ""
            if content:
                history.append({"role": "user", "content": content})
        elif message.type == "tool":
            if content:
                pending_tool_reply = content
        elif message.type == "ai":
            if content:
                history.append({"role": "assistant", "content": content})
                pending_tool_reply = ""

    if pending_tool_reply:
        history.append({"role": "assistant", "content": pending_tool_reply})
    return history

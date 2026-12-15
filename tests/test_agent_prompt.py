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

    graph_builder.build_agent_for_user(
        User(user_id="user-1", display_name="User One"),
        privacy_consent=True,
    )

    prompt = captured["system_prompt"]
    assert isinstance(prompt, str)
    assert "DHARMA" in prompt
    assert "Producción Audiovisual" in prompt
    assert "próximos 7 días" in prompt
    assert "join_waitlist" in prompt
    assert "nombre" in prompt
    assert "apellido" in prompt
    assert "edad" in prompt
    assert "Todos" in prompt
    assert "pásalos" in prompt
    assert "create_booking" in prompt
    assert "✨ ¡Todo confirmado!" in prompt
    assert "🆔 ID:" in prompt
    assert "🎵 Servicio:" in prompt
    assert "📅 Fecha y hora:" in prompt
    assert "🎓 Curso:" in prompt
    assert "👤 Participante:" in prompt
    assert "👥 Participantes:" in prompt
    assert "Cada cita es para un solo participante." in prompt
    assert "No preguntes por la cantidad" in prompt
    assert "de participantes: toda cita es para una sola persona." in prompt
    assert "Producción Musical 🎶" in prompt
    assert "Producción Audiovisual 🎬" in prompt
    assert "Marketing 📣" in prompt
    assert "store their name" in prompt
    assert "has explicitly accepted" in prompt
    assert "The current local date is 2026-12-09." in prompt
    assert "No vuelvas a pedir un dato confirmado" in prompt

    graph_builder.build_agent_for_user(
        User(user_id="user-1", display_name="User One")
    )
    prompt_without_consent = captured["system_prompt"]
    assert isinstance(prompt_without_consent, str)
    assert "has not explicitly accepted" in prompt_without_consent

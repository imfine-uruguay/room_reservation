from types import SimpleNamespace
from xml.etree import ElementTree

import pytest
from fastapi.testclient import TestClient
from langgraph.errors import GraphRecursionError

import web_app
from auth.domain.entities import User
from auth.domain.exceptions import InvalidCredentialsError


class FakeAuthService:
    def login(self, username: str, password: str) -> User:
        if username == "user" and password == "pass":
            return User(user_id="user-1", display_name="User One")
        raise InvalidCredentialsError("Invalid credentials")


class FakeAgent:
    def __init__(self) -> None:
        self.messages: dict[str, list] = {}
        self.configs = []
        self.fail_with: Exception | None = None
        self.return_blank = False
        self.return_tool_fallback = False

    def invoke(self, input_data: dict, config: dict) -> dict:
        if self.fail_with is not None:
            raise self.fail_with
        self.configs.append(config)
        thread_id = config["configurable"]["thread_id"]
        thread_messages = self.messages.setdefault(thread_id, [])
        user_message = input_data["messages"][0]
        if self.return_tool_fallback:
            tool_message = SimpleNamespace(
                type="tool",
                content=(
                    "You don't have any active bookings right now. "
                    "Would you like help making a new reservation?"
                ),
            )
            blank_reply = SimpleNamespace(type="ai", content="")
            thread_messages.extend([user_message, tool_message, blank_reply])
            return {"messages": [user_message, tool_message, blank_reply]}
        if self.return_blank:
            return {
                "messages": [
                    user_message,
                    SimpleNamespace(type="ai", content=" \n"),
                ]
            }
        thread_messages.append(user_message)
        reply = SimpleNamespace(type="ai", content=f"Received: {user_message.content}")
        thread_messages.append(reply)
        return {"messages": [reply]}

    def get_state(self, config: dict) -> SimpleNamespace:
        self.configs.append(config)
        thread_id = config["configurable"]["thread_id"]
        return SimpleNamespace(values={"messages": self.messages.get(thread_id, []).copy()})


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch):
    agent = FakeAgent()
    monkeypatch.setattr(web_app, "init_db", lambda: None)
    monkeypatch.setattr(web_app, "_auth_service", FakeAuthService())
    monkeypatch.setattr(web_app, "build_agent_for_user", lambda *_, **__: agent)
    web_app._sessions.clear()
    with TestClient(web_app.app) as test_client:
        yield test_client, agent
    web_app._sessions.clear()


def test_web_ui_is_served(client) -> None:
    test_client, _ = client
    response = test_client.get("/")
    stylesheet = test_client.get("/static/styles.css")
    icons = [
        test_client.get(f"/icons/{name}.svg")
        for name in ("myapp", "person", "response", "responsed", "secretaria-avatar")
    ]

    assert response.status_code == 200
    assert "DHARMA" in response.text
    assert "Acuerdo de confidencialidad" in response.text
    assert 'id="privacy-consent"' in response.text
    assert "nombre" in response.text
    assert "apellido" in response.text
    assert "edad" in response.text
    assert "paquete" in response.text
    assert "almacenar mis datos personales" in response.text
    assert "proveedor de IA" in response.text
    assert 'id="message-input"' in response.text
    assert 'rel="icon" type="image/svg+xml" href="/icons/secretaria-avatar.svg?v=2"' in response.text
    assert '/static/styles.css' in response.text
    assert stylesheet.status_code == 200
    assert "--paper: #F4F4F6" in stylesheet.text
    assert "--ink: #0D0D0F" in stylesheet.text
    assert "--brass: #E6192E" in stylesheet.text
    assert "--pine: #0D0D0F" in stylesheet.text
    assert all(icon.status_code == 200 for icon in icons)
    assert all("image/svg+xml" in icon.headers["content-type"] for icon in icons)
    assert all(
        ElementTree.fromstring(icon.content).tag == "{http://www.w3.org/2000/svg}svg"
        for icon in icons
    )


def test_web_ui_has_farewell_redirect(client) -> None:
    test_client, _ = client
    response = test_client.get("/")

    assert "const LANDING_URL" in response.text
    assert "function isFarewell" in response.text
    assert "window.location.replace(LANDING_URL)" in response.text
    assert "hasta luego" in response.text
    assert "adios" in response.text


def test_chat_requires_login_and_preserves_session_history(client) -> None:
    test_client, agent = client

    unauthorized = test_client.post("/api/chat", json={"message": "Hello"})
    assert unauthorized.status_code == 401

    login_response = test_client.post(
        "/api/login",
        json={
            "username": "user",
            "password": "pass",
            "privacy_consent": True,
        },
    )
    assert login_response.status_code == 200
    assert "httponly" in login_response.headers["set-cookie"].lower()
    assert test_client.get("/api/session").json() == {"display_name": "User One"}

    response = test_client.post("/api/chat", json={"message": "Check room A"})
    assert response.status_code == 200
    assert response.json() == {"reply": "Received: Check room A"}

    history = test_client.get("/api/history")
    assert history.json()["messages"] == [
        {"role": "user", "content": "Check room A"},
        {"role": "assistant", "content": "Received: Check room A"},
    ]

    original_thread_id = agent.configs[0]["configurable"]["thread_id"]
    assert test_client.post("/api/conversation/new").status_code == 200
    assert test_client.get("/api/history").json() == {"messages": []}

    assert test_client.post("/api/chat", json={"message": "Hello again"}).status_code == 200
    next_thread_id = agent.configs[-1]["configurable"]["thread_id"]
    assert next_thread_id != original_thread_id

    assert test_client.post("/api/logout").status_code == 200
    assert test_client.get("/api/session").status_code == 401


def test_invalid_credentials_do_not_create_a_session(client) -> None:
    test_client, _ = client

    response = test_client.post(
        "/api/login",
        json={
            "username": "wrong",
            "password": "credentials",
            "privacy_consent": True,
        },
    )

    assert response.status_code == 401
    assert test_client.get("/api/session").status_code == 401


def test_valid_login_requires_privacy_consent(client) -> None:
    test_client, _ = client

    response = test_client.post(
        "/api/login",
        json={"username": "user", "password": "pass", "privacy_consent": False},
    )

    assert response.status_code == 400
    assert "acuerdo de confidencialidad" in response.json()["detail"]
    assert test_client.get("/api/session").status_code == 401


def test_blank_agent_output_returns_a_visible_error(client) -> None:
    test_client, agent = client
    test_client.post(
        "/api/login",
        json={"username": "user", "password": "pass", "privacy_consent": True},
    )
    agent.return_blank = True

    response = test_client.post("/api/chat", json={"message": "Show my bookings"})

    assert response.status_code == 502
    assert response.json()["detail"] == "I couldn't prepare a reply this time. Please try again."


def test_chat_uses_booking_tool_message_when_final_agent_message_is_blank(client) -> None:
    test_client, agent = client
    test_client.post(
        "/api/login",
        json={"username": "user", "password": "pass", "privacy_consent": True},
    )
    agent.return_tool_fallback = True

    response = test_client.post("/api/chat", json={"message": "Show my bookings"})

    assert response.status_code == 200
    assert response.json()["reply"] == (
        "You don't have any active bookings right now. "
        "Would you like help making a new reservation?"
    )
    assert test_client.get("/api/history").json()["messages"][-1] == {
        "role": "assistant",
        "content": response.json()["reply"],
    }


def test_agent_runtime_failure_returns_a_friendly_error(client) -> None:
    test_client, agent = client
    test_client.post(
        "/api/login",
        json={"username": "user", "password": "pass", "privacy_consent": True},
    )
    agent.fail_with = GraphRecursionError("agent recursion limit reached")

    response = test_client.post("/api/chat", json={"message": "Show my bookings"})

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "The assistant couldn't complete that request. Please try again."
    )

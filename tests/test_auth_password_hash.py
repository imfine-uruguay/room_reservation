from auth.infrastructure.static_auth_repository import StaticAuthRepository
from core.config.config_manager import ConfigManager


def test_static_auth_repository_accepts_pbkdf2_sha256_password(monkeypatch) -> None:
    users = {
        "User1": {
            "password_hash": (
                "pbkdf2_sha256$600000$19ea6279a39a02aa5a990c6c639f7fae"
                "$7e07b7bd7084de207135e5d52340f935868b849dee15f11beaa2dd5a764e4369"
            ),
            "display_name": "User One",
        }
    }
    monkeypatch.setattr(ConfigManager, "get", lambda key, default=None: users)

    user = StaticAuthRepository().verify("User1", "User1Pass!")

    assert user is not None
    assert user.user_id == "User1"


def test_static_auth_repository_rejects_wrong_password(monkeypatch) -> None:
    users = {
        "User1": {
            "password_hash": (
                "pbkdf2_sha256$600000$19ea6279a39a02aa5a990c6c639f7fae"
                "$7e07b7bd7084de207135e5d52340f935868b849dee15f11beaa2dd5a764e4369"
            ),
            "display_name": "User One",
        }
    }
    monkeypatch.setattr(ConfigManager, "get", lambda key, default=None: users)

    assert StaticAuthRepository().verify("User1", "wrong-password") is None

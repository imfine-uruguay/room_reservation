import hashlib
import hmac

from auth.domain.entities import User
from auth.domain.repositories import AuthRepository
from core.config.config_manager import ConfigManager

_PBKDF2_ITERATIONS = 600_000


def _verify_password(password: str, password_hash: str) -> bool:
    parts = password_hash.split("$")
    if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
        return False

    try:
        iterations = int(parts[1])
        salt = bytes.fromhex(parts[2])
        expected_digest = bytes.fromhex(parts[3])
    except ValueError:
        return False

    if iterations != _PBKDF2_ITERATIONS or not salt or not expected_digest:
        return False

    actual_digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(actual_digest, expected_digest)


class StaticAuthRepository(AuthRepository):
    """Verifies credentials against the fixed users declared in config.yaml.
    """

    def verify(self, username: str, password: str) -> User | None:
        users: dict = ConfigManager.get("auth.users", {}) or {}
        normalized_username = (username or "").strip()
        record = None
        user_id = None

        if normalized_username:
            for candidate_id, candidate_record in users.items():
                if candidate_id == normalized_username:
                    record = candidate_record
                    user_id = candidate_id
                    break

                if str(candidate_record.get("display_name", "")).strip().lower() == normalized_username.lower():
                    record = candidate_record
                    user_id = candidate_id
                    break

        if record is None:
            return None

        password_hash = str(record.get("password_hash", ""))
        if not _verify_password(password, password_hash):
            return None

        return User(user_id=user_id or normalized_username, display_name=record.get("display_name", user_id or normalized_username))

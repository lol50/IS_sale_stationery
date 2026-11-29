"""Connection profile saved by the "Подключение к базе данных" dialog.

The profile (host, port, database, user and the *encrypted* password token) is
serialized to JSON and encrypted with Windows DPAPI before being written to
``%APPDATA%\\StationeryStore\\connection.dat``, so neither the password nor the
other connection details are stored in plain text, and the file is useless
when copied to another computer or Windows account.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

from app.core.config import DatabaseSettings
from app.core.crypto import decrypt_secret, dpapi_protect, dpapi_unprotect

APP_DIR_NAME = "StationeryStore"
PROFILE_FILE_NAME = "connection.dat"


@dataclass(frozen=True)
class ConnectionProfile:
    host: str
    port: int
    name: str
    user: str
    password_token: str

    def to_settings(self) -> DatabaseSettings:
        """Decrypts the password token; raises ``InvalidSecretError`` if it is invalid."""
        return DatabaseSettings(
            host=self.host,
            port=self.port,
            name=self.name,
            user=self.user,
            password=decrypt_secret(self.password_token),
        )


def default_profile_path() -> Path:
    base = os.getenv("APPDATA") or str(Path.home())
    return Path(base) / APP_DIR_NAME / PROFILE_FILE_NAME


def load_profile(path: Path | None = None) -> ConnectionProfile | None:
    """Returns the saved profile, or ``None`` if it is missing or unreadable."""
    path = path or default_profile_path()
    if not path.is_file():
        return None
    try:
        data = json.loads(dpapi_unprotect(path.read_bytes()).decode("utf-8"))
        return ConnectionProfile(
            host=str(data["host"]),
            port=int(data["port"]),
            name=str(data["name"]),
            user=str(data["user"]),
            password_token=str(data["password_token"]),
        )
    except (OSError, ValueError, KeyError, TypeError):
        return None


def save_profile(profile: ConnectionProfile, path: Path | None = None) -> None:
    path = path or default_profile_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(asdict(profile), ensure_ascii=False).encode("utf-8")
    path.write_bytes(dpapi_protect(payload))

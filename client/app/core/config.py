"""Database connection settings.

The installed client takes its connection settings from the encrypted profile
saved by the "Подключение к базе данных" dialog (see ``connection_profile``).
The ``.env`` file is only used by developer tooling (alembic, seed, tests) and
as default values for that dialog.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import URL


def _load_env() -> None:
    """Load .env from the project root, walking up from this file's location.

    Works both when running from source and when frozen into an .exe with
    PyInstaller (the .env is expected next to the executable in that case).
    """
    candidates = [Path.cwd() / ".env"]
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).resolve().parent / ".env")
    else:
        candidates.append(Path(__file__).resolve().parents[3] / ".env")
    for candidate in candidates:
        if candidate.is_file():
            load_dotenv(candidate)
            return


_load_env()

CONNECT_TIMEOUT_SECONDS = 5


@dataclass(frozen=True)
class DatabaseSettings:
    host: str
    port: int
    name: str
    user: str
    # Excluded from repr so the plain password never ends up in logs/tracebacks.
    password: str = field(repr=False)

    @property
    def url(self) -> URL:
        # URL masks the password when converted to str and escapes special characters.
        return URL.create(
            "postgresql+psycopg2",
            username=self.user,
            password=self.password,
            host=self.host,
            port=self.port,
            database=self.name,
        )


def get_database_settings() -> DatabaseSettings:
    """Settings from the environment / .env (developer tooling and dialog defaults).

    ``DATABASE_PASSWORD`` may be either a plain password (local docker setup)
    or an ``enc:v1:`` token, which is decrypted here.
    """
    from app.core.crypto import decrypt_secret, is_encrypted_token

    password = os.getenv("DATABASE_PASSWORD", "")
    if is_encrypted_token(password):
        password = decrypt_secret(password)
    return DatabaseSettings(
        host=os.getenv("DATABASE_HOST", "localhost"),
        port=int(os.getenv("DATABASE_PORT", "5432")),
        name=os.getenv("DATABASE_NAME", "stationery"),
        user=os.getenv("DATABASE_USER", "stationery"),
        password=password,
    )

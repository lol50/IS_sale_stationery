from __future__ import annotations

import sys

import pytest
from cryptography.fernet import Fernet

from app.core import crypto
from app.core.config import DatabaseSettings
from app.core.connection_profile import ConnectionProfile, load_profile, save_profile
from app.core.crypto import (
    InvalidSecretError,
    MasterKeyMissingError,
    decrypt_secret,
    dpapi_protect,
    dpapi_unprotect,
    encrypt_secret,
)

pytestmark = pytest.mark.no_db

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="DPAPI is Windows-only")


@pytest.fixture(autouse=True)
def master_key(monkeypatch: pytest.MonkeyPatch) -> str:
    key = Fernet.generate_key().decode("ascii")
    monkeypatch.setenv(crypto.MASTER_KEY_ENV, key)
    return key


def test_encrypt_decrypt_roundtrip() -> None:
    token = encrypt_secret("p@ss%word/ä")
    assert token.startswith("enc:v1:")
    assert "p@ss" not in token
    assert decrypt_secret(token) == "p@ss%word/ä"


def test_plain_password_is_rejected() -> None:
    with pytest.raises(InvalidSecretError):
        decrypt_secret("stationery")


def test_tampered_token_is_rejected() -> None:
    token = encrypt_secret("stationery")
    tampered = token[:-4] + ("AAAA" if not token.endswith("AAAA") else "BBBB")
    with pytest.raises(InvalidSecretError):
        decrypt_secret(tampered)


def test_token_from_another_key_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    token = encrypt_secret("stationery")
    monkeypatch.setenv(crypto.MASTER_KEY_ENV, Fernet.generate_key().decode("ascii"))
    with pytest.raises(InvalidSecretError):
        decrypt_secret(token)


def test_missing_master_key(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.delenv(crypto.MASTER_KEY_ENV)
    monkeypatch.setattr(crypto, "MASTER_KEY_FILE", tmp_path / "absent.key")
    monkeypatch.setitem(sys.modules, "app.core._master_key", None)
    with pytest.raises(MasterKeyMissingError):
        encrypt_secret("stationery")


def test_password_not_exposed_in_repr_or_url() -> None:
    settings = DatabaseSettings(host="db", port=5432, name="shop", user="app", password="TopSecret!")
    assert "TopSecret" not in repr(settings)
    assert "TopSecret" not in str(settings.url)
    assert settings.url.password == "TopSecret!"


@windows_only
def test_dpapi_roundtrip() -> None:
    blob = dpapi_protect(b"localhost")
    assert b"localhost" not in blob
    assert dpapi_unprotect(blob) == b"localhost"


@windows_only
def test_profile_saved_encrypted(tmp_path) -> None:
    path = tmp_path / "connection.dat"
    profile = ConnectionProfile(
        host="db.local", port=5433, name="stationery", user="clerk",
        password_token=encrypt_secret("stationery"),
    )
    save_profile(profile, path)

    raw = path.read_bytes()
    for plain in (b"db.local", b"clerk", b"stationery", b"enc:v1:"):
        assert plain not in raw

    loaded = load_profile(path)
    assert loaded == profile
    assert loaded.to_settings().password == "stationery"


def test_missing_or_corrupt_profile_returns_none(tmp_path) -> None:
    path = tmp_path / "connection.dat"
    assert load_profile(path) is None
    path.write_bytes(b"garbage")
    assert load_profile(path) is None

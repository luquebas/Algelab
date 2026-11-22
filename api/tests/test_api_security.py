"""Hash de senha e JWT (sem banco)."""

import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import jwt
import pytest

from app.config import Settings
from app.services.security import (
    InvalidToken,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

SETTINGS = Settings(jwt_secret="x" * 40, jwt_expire_minutes=5)


def test_settings_reject_short_secret() -> None:
    with pytest.raises(ValueError):
        Settings(jwt_secret="curto")


def test_settings_env_file_is_repo_root() -> None:
    from app.config import ENV_FILE

    assert ENV_FILE.parent == Path(__file__).resolve().parents[2]


def test_settings_read_env_file_with_bom_from_any_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    env = tmp_path / ".env"
    env.write_text("JWT_SECRET=" + "z" * 40 + "\nJWT_EXPIRE_MINUTES=7\n", encoding="utf-8-sig")
    monkeypatch.delenv("JWT_SECRET", raising=False)
    monkeypatch.delenv("JWT_EXPIRE_MINUTES", raising=False)
    monkeypatch.chdir(tmp_path.parent)  # outro diretório: o caminho não depende do cwd
    settings = Settings(_env_file=env)  # type: ignore[call-arg]
    assert settings.jwt_secret == "z" * 40
    assert settings.jwt_expire_minutes == 7


def test_hash_and_verify() -> None:
    h = hash_password("minha-senha")
    assert h.startswith("$argon2id$")
    assert "minha-senha" not in h
    assert verify_password("minha-senha", h)
    assert not verify_password("outra", h)


def test_verify_without_hash_is_false() -> None:
    assert not verify_password("qualquer", None)


def test_token_round_trip() -> None:
    user_id = uuid.uuid4()
    token = create_access_token(user_id, SETTINGS)
    assert decode_access_token(token, SETTINGS) == user_id


def test_expired_token() -> None:
    past = datetime.now(UTC) - timedelta(minutes=10)
    token = create_access_token(uuid.uuid4(), SETTINGS, now=past)
    with pytest.raises(InvalidToken):
        decode_access_token(token, SETTINGS)


def test_token_with_other_secret() -> None:
    token = create_access_token(uuid.uuid4(), Settings(jwt_secret="y" * 40))
    with pytest.raises(InvalidToken):
        decode_access_token(token, SETTINGS)


@pytest.mark.parametrize(
    "payload",
    [
        {"exp": datetime.now(UTC) + timedelta(minutes=1), "iat": datetime.now(UTC)},
        {
            "sub": "nao-e-uuid",
            "exp": datetime.now(UTC) + timedelta(minutes=1),
            "iat": datetime.now(UTC),
        },
    ],
)
def test_malformed_tokens(payload: dict[str, object]) -> None:
    token = jwt.encode(payload, SETTINGS.jwt_secret, algorithm="HS256")
    with pytest.raises(InvalidToken):
        decode_access_token(token, SETTINGS)


def test_garbage_token() -> None:
    with pytest.raises(InvalidToken):
        decode_access_token("isto.nao.e.jwt", SETTINGS)

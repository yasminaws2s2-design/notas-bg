import jwt
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.core.config import get_settings
from app.modules.auth.dependencies import CurrentUser, require_roles, verify_token
from app.modules.auth.roles import Role


def _token(secret: str, algorithm: str, **claims) -> str:
    encoded = jwt.encode(claims, secret, algorithm=algorithm)
    if isinstance(encoded, bytes):
        return encoded.decode()
    return encoded


def test_verify_token_reads_subject_and_roles():
    settings = get_settings()
    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials=_token(
            settings.jwt_secret,
            settings.jwt_algorithm,
            sub="user-1",
            roles=["user", "admin"],
        ),
    )

    user = verify_token(credentials, settings)

    assert user.subject == "user-1"
    assert user.roles == frozenset({Role.USER, Role.ADMIN})


def test_verify_token_rejects_missing_credentials():
    with pytest.raises(HTTPException) as exc:
        verify_token(None, get_settings())

    assert exc.value.status_code == 401


def test_verify_token_rejects_invalid_signature():
    settings = get_settings()
    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials=_token("outro-segredo", settings.jwt_algorithm, sub="user-1", roles=["user"]),
    )

    with pytest.raises(HTTPException) as exc:
        verify_token(credentials, settings)

    assert exc.value.status_code == 401


def test_require_roles_allows_any_listed_role():
    dependency = require_roles(Role.ADMIN, Role.USER)
    user = CurrentUser(subject="user-1", roles=frozenset({Role.USER}))

    assert dependency(user) is user


def test_require_roles_blocks_user_without_role():
    dependency = require_roles(Role.ADMIN)
    user = CurrentUser(subject="user-1", roles=frozenset({Role.USER}))

    with pytest.raises(HTTPException) as exc:
        dependency(user)

    assert exc.value.status_code == 403
